"""Read-only, bounded adapter for the pinned Khronos validator."""
import json
from pathlib import Path
import subprocess

from .diagnostics import Diagnostic

RUNNER = Path(__file__).with_name("gltf_runner.cjs")
VERSION = "2.0.0-dev.3.10"

def validate_gltf(path, label=None, allowed=None, declared_animations=None, mvr_geometry=False, resource_paths=None):
    label = label or str(path)
    diagnostics = []
    def add(code, category, message, severity="error"):
        diagnostics.append(Diagnostic(code, category, label, message, severity))
    request = {
        "path": str(path.resolve()),
        "format": path.suffix.lower().lstrip("."),
        "allowed": None if allowed is None else sorted(str(p.resolve()) for p in allowed),
    }
    try:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected a regular file, not a symlink")
        result = subprocess.run(
            ["node", "--max-old-space-size=768", str(RUNNER)],
            input=json.dumps(request), encoding="utf-8", capture_output=True,
            timeout=60, check=False,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip()[:2000] or f"Validator exit {result.returncode}")
        payload = json.loads(result.stdout)
        if payload["version"] != VERSION:
            raise ValueError("Unexpected validator version")
        report = payload["report"]
        issues = report["issues"]
        for issue in issues["messages"]:
            severity = {0: "error", 1: "warning", 2: "info", 3: "info"}.get(issue["severity"], "error")
            location = issue.get("pointer") or f"offset {issue['offset']}" if "offset" in issue else issue.get("pointer", "/")
            category = "coverage" if issue["code"] == "UNSUPPORTED_EXTENSION" else "gltf-validator"
            if category == "coverage" and severity == "info":
                severity = "warning"
            add("GLTF_" + issue["code"], category,
                f"{location}: {issue['message']}", severity)
        if issues.get("truncated"):
            add("GLTF_REPORT_TRUNCATED", "coverage", "Issue limit reached; review incomplete")
        if issues["numErrors"] and not any(d.severity == "error" for d in diagnostics):
            add("GLTF_ERRORS", "gltf-validator", "Validator reported errors")
        for failure in payload["failures"]:
            add("GLTF_RESOURCE", "integrity", f"{failure['uri']}: {failure['message']}")
        if mvr_geometry and payload.get("requiredExtensions"):
            add("MVR_GLTF_REQUIRED_EXTENSIONS", "semantic",
                "MVR 1.6 Table 46 requires extensionsRequired to be empty")
        if resource_paths is not None:
            resource_paths.update((path.resolve().parent / name).resolve()
                                  for name in payload["resources"])
        names = payload["animations"]
        if declared_animations is not None and names is not None:
            if sorted(declared_animations) != sorted(name for name in names if name is not None):
                add("GLTF_ANIMATION_METADATA", "catalog", "Declared animation names differ from model clips")
        return diagnostics
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        add("GLTF_TOOL", "tooling", str(exc))
        return diagnostics
