"""Validate catalog metadata and local payload integrity."""
import hashlib
import json
from pathlib import Path
import unicodedata

from jsonschema import Draft202012Validator, FormatChecker
from .diagnostics import Diagnostic
from .safety import local_file
from .xml_schema import validate_package, verify_schemas
from .gltf import validate_gltf
from .images import IMAGE_SUFFIXES, validate_image_file
from .publication import publication_checks

ROOTS = ("assets", "examples/mvr")

def load_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError(f"Non-JSON constant: {value}")
    return json.loads(path.read_text(encoding="utf-8"),
                      object_pairs_hook=pairs, parse_constant=reject_constant)

def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()

def validate_catalog(root, publication=False):
    diagnostics = verify_schemas() if publication else []
    def error(code, path, message, category="catalog"):
        diagnostics.append(Diagnostic(code, category, path, message))
    try:
        schema = load_json(root / "catalog/schema.json")
        index = load_json(root / "catalog/index.json")
        Draft202012Validator.check_schema(schema)
    except Exception as exc:
        error("CATALOG_READ", "catalog", str(exc))
        return diagnostics
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for issue in sorted(validator.iter_errors(index), key=lambda x: list(map(str, x.absolute_path))):
        error("CATALOG_SCHEMA", "catalog/index.json",
              f"{issue.json_path}: {issue.message}")
    if diagnostics:
        return diagnostics
    assets = set()
    packs = set()
    listed = set()
    portable_paths = {}
    verified = {}
    for asset in index["assets"]:
        issue_start = len(diagnostics)
        used_resources = set()
        raw_buffers = {}
        key = (asset["id"], asset["version"])
        if key in assets:
            error("ASSET_DUPLICATE", key[0], f"Duplicate version {key[1]}")
        assets.add(key)
        paths = set()
        primary = [f for f in asset["files"] if f["role"] == "primary"]
        if len(primary) != 1:
            error("ASSET_PRIMARY", key[0], "Exactly one primary file required")
        elif Path(primary[0]["path"]).suffix.lower() != "." + asset["kind"]:
            error("ASSET_KIND", primary[0]["path"], "Primary suffix differs from asset kind")
        for record in asset["files"]:
            name = record["path"]
            if name in paths:
                error("FILE_DUPLICATE", name, "Duplicate file within asset")
            paths.add(name)
            listed.add(name)
            portable = unicodedata.normalize("NFC", name).casefold()
            if portable in portable_paths and portable_paths[portable] != name:
                error("FILE_COLLISION", name, "Case or Unicode collision")
            portable_paths[portable] = name
            if not any(name.startswith(prefix + "/") for prefix in (*ROOTS, "LICENSES")):
                error("FILE_LOCATION", name, "Outside designated resource roots")
                continue
            try:
                file = local_file(root, name)
                if name not in verified:
                    verified[name] = (file.stat().st_size, digest(file))
                size, sha = verified[name]
                if size != record["size_bytes"]:
                    error("FILE_SIZE", name, "Size mismatch", "integrity")
                if sha != record["sha256"]:
                    error("FILE_HASH", name, "SHA-256 mismatch", "integrity")
                if record["role"] == "dependency" and file.suffix.lower() == ".bin":
                    raw_buffers[name] = file.resolve()
                if file.suffix.lower() in (".gdtf", ".mvr"):
                    diagnostics.extend(validate_package(file, name))
                elif file.suffix.lower() in (".glb", ".gltf"):
                    allowed = []
                    for dependency in asset["files"]:
                        if dependency["role"] == "dependency":
                            allowed.append(local_file(root, dependency["path"]))
                    names = asset.get("animations") if record["role"] == "primary" else None
                    diagnostics.extend(validate_gltf(file, name, allowed, names, resource_paths=used_resources))
                elif file.suffix.lower() in IMAGE_SUFFIXES or record["role"] in ("preview", "symbol"):
                    diagnostics.extend(validate_image_file(file, name))
            except (OSError, ValueError) as exc:
                error("FILE_READ", name, str(exc), "integrity")
        for notice in asset["rights"]["notices"]:
            if notice not in {f["path"] for f in asset["files"] if f["role"] == "notice"}:
                error("NOTICE_REFERENCE", notice, "Notice must be a listed notice file")
        if any(t["result"] == "fail" for t in asset["review"]["application_tests"]):
            error("REVIEW_FAILURE", key[0], "Recorded application test failure", "publication")
        if publication:
            for name, file in sorted(raw_buffers.items()):
                if file not in used_resources:
                    error("PUBLICATION_UNUSED_BUFFER", name, "Raw buffer was not resolved by a glTF validator", "publication")
            diagnostics.extend(publication_checks(asset, diagnostics[issue_start:]))
    for pack in index["packs"]:
        key = (pack["id"], pack["version"])
        if key in packs:
            error("PACK_DUPLICATE", key[0], f"Duplicate version {key[1]}")
        packs.add(key)
        references = set()
        for item in pack["assets"]:
            ref = (item["id"], item["version"])
            if ref not in assets:
                error("PACK_REFERENCE", key[0], f"Unknown asset {ref}")
            if ref in references:
                error("PACK_DUPLICATE_REFERENCE", key[0], f"Repeated asset {ref}")
            references.add(ref)
    for prefix in ROOTS:
        directory = root / prefix
        if not directory.exists():
            continue
        if directory.is_symlink():
            error("FILE_SYMLINK", prefix, "Resource root is a symlink")
            continue
        for file in sorted(directory.rglob("*")):
            name = file.relative_to(root).as_posix()
            if file.is_symlink():
                error("FILE_SYMLINK", name, "Symlink in resource tree")
            elif file.is_file() and file.name not in ("README.md", ".gitkeep") and name not in listed:
                error("FILE_UNLISTED", name, "Resource is not listed in catalog")
    return diagnostics
