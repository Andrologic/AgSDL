"""Command line: python3 -m agsdl [--json] [--modules DIR] DOCUMENT..."""

import argparse
import json
import sys

from .project import validate_path
from .validator import MODULES_DIR, ModuleError, load_modules


def main(argv=None):
    parser = argparse.ArgumentParser(prog="agsdl", description="Validate AgSDL documents and project folders.")
    parser.add_argument("documents", nargs="+", metavar="DOCUMENT")
    parser.add_argument("--json", action="store_true", help="print JSON reports")
    parser.add_argument("--modules", default=MODULES_DIR, help="directory of harness modules")
    parser.add_argument("--require-verified-harnesses", action="store_true",
                        help="also exit 1 if any harness has no module")
    args = parser.parse_args(argv)
    try:
        modules = load_modules(args.modules)
    except ModuleError as error:
        print(f"agsdl: invalid harness module: {error}", file=sys.stderr)
        return 2
    status = 0
    reports = {}
    for path in args.documents:
        try:
            report = validate_path(path, modules)
        except OSError as error:
            print(f"agsdl: {error}", file=sys.stderr)
            return 2
        if not report.valid or (args.require_verified_harnesses and any(
                item["code"] == "HARNESS_UNVERIFIED" for item in report.diagnostics)):
            status = 1
        if args.json:
            reports[path] = report.as_json()
            continue
        errors = sum(1 for d in report.diagnostics if d["severity"] == "error")
        warnings = len(report.diagnostics) - errors
        verdict = "valid" if report.valid else "invalid"
        print(f"{path}: {verdict} ({errors} errors, {warnings} warnings)")
        for item in report.diagnostics:
            print(f"  {item['severity']:<7}  {item['code']:<24} {item['path'] or '/'}  {item['message']}")
        for name, info in report.joins.items():
            print(f"  join {name}: origin {info['origin']}, branches {', '.join(info['branches'])}")
    if args.json:
        output = reports[args.documents[0]] if len(args.documents) == 1 else reports
        print(json.dumps(output, indent=2, ensure_ascii=False))
    return status


if __name__ == "__main__":
    sys.exit(main())
