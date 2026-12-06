"""Peralibrary validation foundation CLI."""
import argparse
import json
from pathlib import Path
from .catalog import validate_catalog
from .diagnostics import Diagnostic
from .xml_schema import validate_package
from .gltf import validate_gltf
from .images import IMAGE_SUFFIXES, validate_image_file

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog", help="Check metadata, integrity and available format validators")
    sub.add_parser("repository", help="Check repository and block publication pending full validation")
    asset = sub.add_parser("asset", help="Check supported package, model or image")
    asset.add_argument("path", type=Path)
    footprint = sub.add_parser("footprint", help="Report effective addresses by mode and break for GDTF")
    footprint.add_argument("path", type=Path)
    args = parser.parse_args()
    footprints = []
    if args.command == "asset":
        suffix = args.path.suffix.lower()
        if suffix in (".glb", ".gltf"):
            diagnostics = validate_gltf(args.path)
        elif suffix in IMAGE_SUFFIXES:
            diagnostics = validate_image_file(args.path)
        else:
            diagnostics = validate_package(args.path)
    elif args.command == "footprint":
        if args.path.suffix.lower() != ".gdtf":
            diagnostics = [Diagnostic("FOOTPRINT_FORMAT", "coverage", str(args.path), "Expected a GDTF file")]
        else:
            diagnostics = validate_package(args.path, footprint_reports=footprints)
    else:
        diagnostics = validate_catalog(args.root, publication=args.command == "repository")
    passed = not any(d.severity == "error" for d in diagnostics)
    report = {"scope": args.command, "coverage": "selected-format-and-integrity-checks",
              "standards_conformance_verified": False, "passed": passed,
              "diagnostics": [d.as_dict() for d in diagnostics]}
    if args.command == "footprint":
        complete = bool(footprints) and all(mode["complete"] for mode in footprints)
        report["footprints"] = footprints
        report["footprint_complete"] = complete
        passed = passed and complete
        report["passed"] = passed
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        if args.command == "footprint":
            for mode in footprints:
                print(f"Mode {mode['mode']}: {'complete' if mode['complete'] else 'unresolved'}")
                for br in mode["breaks"]:
                    print(f"  Break {br['break']}: footprint {br['footprint']}, occupied {br['occupied_bytes']}, gaps {br['unoccupied_bytes']}")
        for d in diagnostics:
            print(f"{d.severity.upper()} {d.code} [{d.category}] {d.path}: {d.message}")
        print(f"{'PASS' if passed else 'FAIL'}: {args.command} integrity and available format checks only; full standards conformance not verified.")
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
