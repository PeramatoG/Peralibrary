"""Peralibrary validation foundation CLI."""
import argparse
import json
from pathlib import Path
from .catalog import validate_catalog, load_json
from .maintenance import validate_asset, validate_folder, prepare_manifest, check_history
from .publication import warning_fingerprint
from .diagnostics import Diagnostic
from .xml_schema import validate_package

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog", help="Check metadata, integrity and available format validators")
    sub.add_parser("repository", help="Check repository and evidence-bound publication policy")
    asset = sub.add_parser("asset", help="Check supported package, model or image")
    asset.add_argument("path", type=Path)
    footprint = sub.add_parser("footprint", help="Report effective addresses by mode and break for GDTF")
    footprint.add_argument("path", type=Path)
    folder = sub.add_parser('folder', help='Check supported resources in a local directory')
    folder.add_argument('path', type=Path)
    prepare = sub.add_parser('prepare', help='Fill hashes in a single draft asset manifest; stdout only')
    prepare.add_argument('path', type=Path)
    history = sub.add_parser('history', help='Check immutable published versions against a base commit')
    history.add_argument('--base', required=True)
    args = parser.parse_args()
    footprints = []
    reports, skipped = [], []
    if args.command == 'prepare':
        try:
            asset_record, approval_hash = prepare_manifest(args.root, load_json(args.path))
            print(json.dumps({'asset': asset_record, 'asset_sha256': approval_hash}, indent=2, ensure_ascii=True))
            return 0
        except (OSError, ValueError, KeyError, TypeError) as exc:
            import sys
            print(f'PREPARE_FAILED: {exc}', file=sys.stderr)
            return 1
    if args.command == "asset":
        diagnostics = validate_asset(args.path)
    elif args.command == "folder":
        diagnostics, reports, skipped = validate_folder(args.path)
    elif args.command == "history":
        diagnostics = check_history(args.root, args.base)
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
              "diagnostics": [{**d.as_dict(), **({"warning_sha256": warning_fingerprint(d)} if d.severity == "warning" else {})} for d in diagnostics]}
    if args.command == "folder":
        report["files"] = reports
        report["skipped"] = skipped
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
        if args.command == "folder":
            for item in reports:
                status = "FAIL" if not item["passed"] else "REVIEW" if item["coverage_incomplete"] or item["warnings"] else "PASS"
                print(f"{status}: {item['path']}")
            for name in skipped:
                print(f"SKIPPED: {name}")
        for d in diagnostics:
            print(f"{d.severity.upper()} {d.code} [{d.category}] {d.path}: {d.message}")
        print(f"{'PASS' if passed else 'FAIL'}: {args.command} integrity and available format checks only; full standards conformance not verified.")
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
