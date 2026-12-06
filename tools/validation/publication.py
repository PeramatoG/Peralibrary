"""Evidence-bound publication policy, not automated legal or visual approval."""
import hashlib
import json
from pathlib import PurePosixPath

from .diagnostics import Diagnostic

POLICY_VERSION = 1
STANDARDS = {"gdtf": "GDTF 1.2", "mvr": "MVR 1.6", "glb": "glTF 2.0",
             "gltf": "glTF 2.0", "svg": "SVG"}
UNCLEARED = {"unknown", "none", "noassertion", "unlicensed", "pending", "test",
             "all rights reserved", "not reviewed", "tbd"}

def fingerprint(asset):
    """Bind the human review to all metadata and declared file hashes."""
    data = {**asset, "review": {k: v for k, v in asset["review"].items()
                                if k != "approval"}}
    payload = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def warning_fingerprint(diagnostic):
    payload = json.dumps(diagnostic.as_dict(), sort_keys=True,
                         separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def publication_checks(asset, issues):
    result = []
    label = f"{asset['id']}@{asset['version']}"
    def block(code, message):
        result.append(Diagnostic(code, "publication", label, message))

    if asset["standard"] != STANDARDS[asset["kind"]]:
        block("PUBLICATION_STANDARD", "Catalog standard does not match the supported format target")
    rights = asset["rights"]
    if (rights["license"].strip().casefold() in UNCLEARED
            or not rights["license"].strip()
            or not all(item.strip() for item in rights["evidence"])
            or not rights["attribution"].strip()
            or not rights["embedded_components"].strip()):
        block("PUBLICATION_RIGHTS", "Explicit rights, attribution and component evidence required")
    if not all(item.strip() for item in asset["review"]["evidence"]):
        block("PUBLICATION_EVIDENCE", "Review evidence must not be blank")
    if not any(t["result"] == "pass" and all(t[field].strip() for field in
               ("application", "version", "operation")) for t in asset["review"]["application_tests"]):
        block("PUBLICATION_INTEROPERABILITY", "At least one documented successful application test is required")

    # A bin is only a potential glTF dependency. Actual dependency resolution
    # remains the responsibility of the format validator.
    for record in asset["files"]:
        path = PurePosixPath(record["path"])
        role = record["role"]
        if role == "notice":
            if not record["path"].startswith("LICENSES/") or path.suffix.lower() not in (".txt", ".md"):
                block("PUBLICATION_FILE_ROLE", f"Notice must be a text file in LICENSES/: {path}")
        elif record["path"].startswith("LICENSES/"):
            block("PUBLICATION_FILE_ROLE", f"Non-notice in LICENSES/: {path}")
        elif role == "dependency" and path.suffix.lower() not in (
                ".bin", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".gdtf", ".glb", ".gltf"):
            block("PUBLICATION_FILE_COVERAGE", f"Dependency format not covered: {path}")
        elif role == "dependency" and path.suffix.lower() == ".bin" and asset["kind"] != "gltf":
            block("PUBLICATION_FILE_COVERAGE", f"Raw buffer outside standalone glTF: {path}")

    for d in issues:
        if d.category == "coverage" and d.severity != "error":
            block("PUBLICATION_COVERAGE", f"{d.code} at {d.path}: required check not completed")

    approval = asset["review"].get("approval")
    if not approval:
        block("PUBLICATION_NOT_READY", "Maintainer review approval is missing")
        return result
    if approval["policy_version"] != POLICY_VERSION:
        block("PUBLICATION_POLICY", "Approval uses an outdated publication policy")
    if approval["asset_sha256"] != fingerprint(asset):
        block("PUBLICATION_REVIEW_STALE", "Asset metadata or file hashes changed after review")
    if not approval["reviewer"].strip() or not all(approval[x] for x in
               ("rights_confirmed", "technical_reviewed", "visual_reviewed")):
        block("PUBLICATION_REVIEW_INCOMPLETE", "Named reviewer and explicit review confirmations required")
    acknowledgements = {}
    for item in approval["acknowledged_warnings"]:
        key = item["sha256"]
        if key in acknowledgements or not item["reason"].strip():
            block("PUBLICATION_WARNING_REVIEW", "Duplicate or empty warning acknowledgement")
        acknowledgements[key] = item["reason"]
    required = {warning_fingerprint(d) for d in issues
                if d.severity == "warning" and d.category != "coverage"}
    if required - acknowledgements.keys():
        block("PUBLICATION_WARNING_REVIEW", "One or more current warnings lack explicit justification")
    if acknowledgements.keys() - required:
        block("PUBLICATION_WARNING_STALE", "Warning acknowledgement no longer matches current diagnostics")
    return result
