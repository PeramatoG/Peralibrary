"""Peralibrary validation foundation CLI."""
import argparse
import json
from pathlib import Path
from .catalog import validate_catalog
from .diagnostics import Diagnostic
from .safety import inspect_archive

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog", help="Check metadata and file integrity only")
    sub.add_parser("repository", help="Check repository and block publication pending full validation")
    asset = sub.add_parser("asset", help="Check GDTF/MVR ZIP integrity only")
    asset.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "asset":
        required = {".gdtf": "description.xml", ".mvr": "GeneralSceneDescription.xml"}.get(args.path.suffix.lower())
        if required:
            diagnostics = inspect_archive(args.path, required)
        else:
            diagnostics = [Diagnostic("UNSUPPORTED_FORMAT", "coverage", str(args.path),
                                      "Format validator not implemented")]
    else:
        diagnostics = validate_catalog(args.root, publication=args.command == "repository")
    passed = not any(d.severity == "error" for d in diagnostics)
    report = {"scope": args.command, "coverage": "foundation-only",
              "standards_conformance_verified": False, "passed": passed,
              "diagnostics": [d.as_dict() for d in diagnostics]}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        for d in diagnostics:
            print(f"{d.severity.upper()} {d.code} [{d.category}] {d.path}: {d.message}")
        print(f"{'PASS' if passed else 'FAIL'}: {args.command} foundation checks only; standards conformance not verified.")
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
