"""Small, read-only helpers for maintaining the repository, not an asset editor."""
import copy
from pathlib import Path
import subprocess

from jsonschema import Draft202012Validator, FormatChecker
from .catalog import load_json, digest, ROOTS
from .diagnostics import Diagnostic
from .gltf import validate_gltf
from .images import IMAGE_SUFFIXES, validate_image_file
from .publication import fingerprint
from .safety import local_file, MAX_FILE
from .xml_schema import validate_package, SCHEMAS

SUPPORTED = frozenset((*SCHEMAS, ".glb", ".gltf", *IMAGE_SUFFIXES))
MAX_FOLDER_ENTRIES = 10000
MAX_CANDIDATES = 256

def validate_asset(path, label=None):
    suffix = path.suffix.lower()
    if suffix in (".glb", ".gltf"):
        return validate_gltf(path, label)
    if suffix in IMAGE_SUFFIXES:
        return validate_image_file(path, label)
    return validate_package(path, label)

def validate_folder(directory):
    """Scan only supported standalone inputs; package internals are not extracted."""
    issues, reports, skipped = [], [], []
    def error(code, path, message):
        issues.append(Diagnostic(code, "integrity", str(path), message))
    if directory.is_symlink() or not directory.is_dir():
        error("FOLDER_READ", directory, "Expected a real directory")
        return issues, reports, skipped
    pending = [directory]
    candidates = []
    count = 0
    try:
        while pending:
            current = pending.pop()
            for path in sorted(current.iterdir()):
                count += 1
                if count > MAX_FOLDER_ENTRIES:
                    raise ValueError("Folder entry limit exceeded")
                name = path.relative_to(directory).as_posix()
                if path.is_symlink():
                    error("FOLDER_SYMLINK", name, "Symbolic links are not followed")
                elif path.is_dir():
                    pending.append(path)
                elif path.is_file() and path.suffix.lower() in SUPPORTED:
                    candidates.append(path)
                    if len(candidates) > MAX_CANDIDATES:
                        raise ValueError("Candidate count limit exceeded")
                else:
                    skipped.append(name)
        for path in sorted(candidates):
            name = path.relative_to(directory).as_posix()
            diagnostics = validate_asset(path, name)
            issues.extend(diagnostics)
            reports.append({"path": name,
                            "passed": not any(d.severity == "error" for d in diagnostics),
                            "coverage_incomplete": any(d.category == "coverage" for d in diagnostics),
                            "warnings": sum(d.severity == "warning" for d in diagnostics)})
        if not candidates:
            error("FOLDER_EMPTY", directory, "No supported candidate files")
    except (OSError, ValueError) as exc:
        error("FOLDER_READ", directory, str(exc))
    return issues, reports, sorted(skipped)

def prepare_manifest(root, draft):
    """Fill declared file records; do not copy files, edit the index or approve."""
    asset = copy.deepcopy(draft)
    if not isinstance(asset, dict) or not isinstance(asset.get("files"), list):
        raise ValueError("Expected a single asset object with a files list")
    for record in asset["files"]:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError("Each file requires a repository-relative path")
        name = record["path"]
        if not any(name.startswith(prefix + "/") for prefix in (*ROOTS, "LICENSES")):
            raise ValueError(f"Outside designated resource roots: {name}")
        path = local_file(root, name)
        size = path.stat().st_size
        if not 1 <= size <= MAX_FILE:
            raise ValueError(f"File outside size limits: {name}")
        record["size_bytes"] = size
        record["sha256"] = digest(path)
    # Always invalidate approval in a prepared draft. Never fabricate review.
    if isinstance(asset.get("review"), dict):
        asset["review"].pop("approval", None)
    schema = load_json(root / "catalog/schema.json")
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors({"schema_version": 1, "assets": [asset], "packs": []}),
                    key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        raise ValueError("; ".join(f"{e.json_path}: {e.message}" for e in errors))
    return asset, fingerprint(asset)

def compare_versions(previous, current):
    """Existing versions retain their payload, identity, source and rights.

    Review/approval can be updated. Removing entries is permitted for takedowns;
    this base comparison is not a complete historical tombstone registry.
    """
    issues = []
    for group in ("assets", "packs"):
        old = {(x["id"], x["version"]): x for x in previous[group]}
        for item in current[group]:
            key = (item["id"], item["version"])
            if key not in old:
                continue
            def content(record):
                return {k: v for k, v in record.items() if k != "review"}
            if content(item) != content(old[key]):
                issues.append(Diagnostic("PUBLISHED_VERSION_CHANGED", "publication",
                    f"{key[0]}@{key[1]}", "Published version changed; register a new version"))
    return issues

def check_history(root, base):
    try:
        # Only exact Git object IDs from the calling workflow; no arbitrary revisions.
        if len(base) != 40 or any(c not in "0123456789abcdef" for c in base):
            raise ValueError("Expected a full lowercase Git commit SHA")
        result = subprocess.run(["git", "show", base + ":catalog/index.json"],
            cwd=root, capture_output=True, encoding="utf-8", timeout=30, check=True)
        import json
        return compare_versions(json.loads(result.stdout), load_json(root / "catalog/index.json"))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        return [Diagnostic("HISTORY_READ", "tooling", "catalog/index.json", str(exc))]
