"""Offline, read-only XSD checks against exact pinned official schemas."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import zipfile
import zlib

from lxml import etree

from .diagnostics import Diagnostic
from .schema_reconciliation import structure_schema, STRUCTURE_RULE
from .gdtf_semantics import validate_gdtf_semantics
from .mvr_semantics import validate_mvr_semantics
from .safety import inspect_archive, MAX_ARCHIVE, MAX_ENTRIES

SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas"
MAX_XML = 16 * 1024 * 1024
REVISION = "e199c6ed635de23cb5ebf9654ee54a358775a065"

@dataclass(frozen=True)
class Schema:
    kind: str
    version: tuple
    member: str
    path: str
    sha256: str

SCHEMAS = {
    ".gdtf": Schema("gdtf", (1, 2), "description.xml", "gdtf/gdtf.xsd",
                   "13a044d297f19d0437965657fb21d02f7b2b02541aabeba5f11e5000074ac2f2"),
    ".mvr": Schema("mvr", (1, 6), "GeneralSceneDescription.xml", "mvr/mvr.xsd",
                  "85bc42015b706b2ab2bcc2ce69649e7245272b3606217263c90126cda21cb86c"),
}

class NoExternalResources(etree.Resolver):
    def resolve(self, url, public_id, context):
        raise OSError("External XML/schema resources are forbidden")

def parse_xml(data):
    parser = etree.XMLParser(resolve_entities=False, load_dtd=False,
                             no_network=True, recover=False, huge_tree=False)
    parser.resolvers.add(NoExternalResources())
    root = etree.fromstring(data, parser=parser)
    if root.getroottree().docinfo.doctype:
        raise ValueError("DOCTYPE declarations are forbidden by library safety policy")
    return root

def load_schema(descriptor, schema_root=SCHEMA_ROOT, reconcile_structure=False):
    data = (schema_root / descriptor.path).read_bytes()
    if hashlib.sha256(data).hexdigest() != descriptor.sha256:
        raise ValueError(f"Official schema checksum mismatch: {descriptor.path}")
    root = parse_xml(data)
    ns = {"xs": "http://www.w3.org/2001/XMLSchema"}
    if root.xpath("//xs:include | //xs:import | //xs:redefine", namespaces=ns):
        raise ValueError("External schema dependencies are not supported")
    if reconcile_structure:
        return structure_schema(root, descriptor)
    return etree.XMLSchema(root)

def document_version(root, descriptor):
    # Parse integer components rather than treating versions as floats.
    if descriptor.kind == "gdtf":
        raw = root.get("DataVersion", "").strip()
        match = re.fullmatch(r"([+]?[0-9]+)\.([0-9]+)", raw)
        return tuple(map(int, match.groups())) if match else None
    parts = [root.get(name, "").strip() for name in ("verMajor", "verMinor")]
    return tuple(map(int, parts)) if all(re.fullmatch(r"[+]?[0-9]+", p) for p in parts) else None

def verify_schemas(schema_root=SCHEMA_ROOT):
    diagnostics = []
    for descriptor in SCHEMAS.values():
        try:
            load_schema(descriptor, schema_root)
            if descriptor.kind == 'gdtf':
                load_schema(descriptor, schema_root, reconcile_structure=True)
        except (OSError, ValueError, etree.LxmlError) as exc:
            diagnostics.append(Diagnostic("SCHEMA_LOAD", "tooling", descriptor.path, str(exc)))
    return diagnostics

def validate_document(data, descriptor, label, schema_root=SCHEMA_ROOT, footprint_reports=None):
    diagnostics = []
    def error(code, category, message):
        diagnostics.append(Diagnostic(code, category, label, message))
    if len(data) > MAX_XML:
        error("XML_LIMIT", "integrity", "XML exceeds library safety limit")
        return diagnostics
    try:
        root = parse_xml(data)
    except ValueError as exc:
        error("XML_UNSAFE", "integrity", str(exc))
        return diagnostics
    except (etree.XMLSyntaxError, OSError) as exc:
        error("XML_PARSE", "structure", str(exc))
        return diagnostics
    try:
        validator = load_schema(descriptor, schema_root)
    except (OSError, ValueError, etree.LxmlError) as exc:
        error("SCHEMA_LOAD", "tooling", str(exc))
        return diagnostics
    try:
        version = document_version(root, descriptor)
    except ValueError:
        version = None
    if version != descriptor.version:
        target = ".".join(map(str, descriptor.version))
        error("VERSION_UNSUPPORTED", "coverage", f"Only {descriptor.kind.upper()} {target} is targeted; not a claim that other versions are invalid")
        return diagnostics
    raw_valid = validator.validate(root)
    raw_issues = list(validator.error_log)
    # Scope the alternate schema to actual standard Structure nodes.
    # Run even when the official XSD passes, to reject the inherited
    # Geometry/Break attributes/children which the prose does not define.
    uses_structure = descriptor.kind == "gdtf" and any(
        True for _ in root.iter("Structure"))
    if uses_structure:
        try:
            effective = load_schema(descriptor, schema_root, reconcile_structure=True)
        except (OSError, ValueError, etree.LxmlError) as exc:
            error("SCHEMA_LOAD", "tooling", str(exc))
            return diagnostics
        if not effective.validate(root):
            for issue in effective.error_log:
                error("XSD_VALIDATION", "schema",
                      f"Specification-aligned XSD ({STRUCTURE_RULE}); line {issue.line}, {issue.path or '/'}: {issue.message}")
            return diagnostics
        if not raw_valid:
            for issue in raw_issues:
                diagnostics.append(Diagnostic(
                    STRUCTURE_RULE, "compatibility", label,
                    f"Official XSD {REVISION}; line {issue.line}, {issue.path or '/'}: {issue.message}; "
                    "document passes the narrowly corrected Structure schema (GDTF 1.2 Tables 34, 53)",
                    "warning"))
    elif not raw_valid:
        for issue in raw_issues:
            error("XSD_VALIDATION", "schema",
                  f"Official XSD {REVISION}; line {issue.line}, {issue.path or '/'}: {issue.message}")
        return diagnostics
    if descriptor.kind == "gdtf":
        diagnostics.extend(validate_gdtf_semantics(root, label, footprint_reports))
    elif descriptor.kind == "mvr":
        diagnostics.extend(validate_mvr_semantics(root, label))
    return diagnostics

def validate_package(path, label=None, schema_root=SCHEMA_ROOT, budget=None, footprint_reports=None):
    label = label or str(path)
    descriptor = SCHEMAS.get(path.suffix.lower())
    if descriptor is None:
        return [Diagnostic("UNSUPPORTED_FORMAT", "coverage", label,
                           "Format validator not implemented")]
    from .embedded import Budget, validate_embedded
    budget = budget or Budget()
    # Reserve declared decompression work before streaming archive integrity.
    # This includes nested packages with no model files to stage.
    try:
        budget.check()
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ARCHIVE:
            return inspect_archive(path, descriptor.member, label)
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ENTRIES:
                return [Diagnostic("ZIP_LIMIT", "integrity", label, "Too many entries")]
            size = sum(item.file_size for item in entries)
        if size > budget.remaining:
            raise ValueError("Cumulative archive decompression budget exceeded")
        budget.remaining -= size
    except ValueError as exc:
        return [Diagnostic("RESOURCE_VALIDATION_LIMIT_OR_READ", "integrity", label, str(exc))]
    except (OSError, EOFError, RuntimeError, zipfile.BadZipFile):
        # Let the existing integrity checker produce its usual diagnostic.
        pass
    diagnostics = inspect_archive(path, descriptor.member, label)
    if diagnostics:
        return diagnostics
    internal = f"{label}!/{descriptor.member}"
    try:
        with zipfile.ZipFile(path) as archive:
            item = archive.getinfo(descriptor.member)
            if item.file_size > MAX_XML:
                return [Diagnostic("XML_LIMIT", "integrity", internal,
                                   "XML exceeds library safety limit")]
            with archive.open(item) as stream:
                data = stream.read(MAX_XML + 1)
    except (OSError, ValueError, EOFError, RuntimeError, KeyError, zipfile.BadZipFile, zlib.error) as exc:
        return [Diagnostic("XML_READ", "integrity", internal, str(exc))]
    diagnostics = validate_document(data, descriptor, internal, schema_root, footprint_reports)
    if not any(d.severity == "error" for d in diagnostics):
        diagnostics.extend(validate_embedded(path, parse_xml(data), descriptor.kind, label, schema_root, budget))
    return diagnostics
