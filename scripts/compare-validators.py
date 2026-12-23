#!/usr/bin/env python3
"""Compare two complete sets of static reports without running either validator."""

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def invalid_number(token):
    raise ValueError(f"invalid JSON number {token!r}")


def read_object(path):
    data = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=invalid_number,
    )
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return data


def expectations():
    cases = {}
    corpus = ROOT / "conformance"
    for suite in (corpus, corpus / "0.5.0", corpus / "0.7.0"):
        expected = read_object(suite / "expected.json")
        files = {path.stem: path for path in (suite / "cases").glob("*.json")}
        if not files or files.keys() != expected.keys():
            raise ValueError(f"case files and expectations disagree in {suite}")
        for name, path in files.items():
            cases[path.relative_to(ROOT).as_posix()] = expected[name]
    return cases


def check_reports(path, cases):
    reports = read_object(path)
    if reports.keys() != cases.keys():
        missing = sorted(cases.keys() - reports.keys())
        extra = sorted(reports.keys() - cases.keys())
        raise ValueError(f"{path}: missing {missing}, unexpected {extra}")
    for name, report in reports.items():
        if not (
            isinstance(report, dict)
            and report.get("contract") in ("agsdl-0.4.0", "agsdl-0.5.0", "agsdl-0.7.0")
            and isinstance(report.get("valid"), bool)
            and isinstance(report.get("joins"), dict)
            and isinstance(report.get("diagnostics"), list)
        ):
            raise ValueError(f"{path}: malformed report for {name}")
        for join in report["joins"].values():
            if not (
                isinstance(join, dict)
                and isinstance(join.get("origin"), str)
                and isinstance(join.get("branches"), list)
                and all(isinstance(branch, str) for branch in join["branches"])
            ):
                raise ValueError(f"{path}: malformed join for {name}")
        for diagnostic in report["diagnostics"]:
            if not (
                isinstance(diagnostic, dict)
                and diagnostic.get("severity") in ("error", "warning")
                and isinstance(diagnostic.get("code"), str)
                and isinstance(diagnostic.get("path"), str)
                and isinstance(diagnostic.get("message"), str)
            ):
                raise ValueError(f"{path}: malformed diagnostic for {name}")
    return reports


def codes(report, severity):
    return sorted({d["code"] for d in report["diagnostics"] if d["severity"] == severity})


def locations(report):
    result = {}
    for diagnostic in report["diagnostics"]:
        key = (diagnostic["severity"], diagnostic["code"])
        result.setdefault(key, set()).add(diagnostic["path"])
    return result


def compare(cases, left, right):
    failures = {"left": [], "right": []}
    differences = {"contract": [], "joins": []}
    paths = []
    for name, expected in sorted(cases.items()):
        for side, report in (("left", left[name]), ("right", right[name])):
            if (
                report["valid"] != (not expected["errors"])
                or codes(report, "error") != expected["errors"]
                or codes(report, "warning") != expected["warnings"]
            ):
                failures[side].append(name)
        for field in differences:
            if left[name][field] != right[name][field]:
                differences[field].append(name)
        a, b = locations(left[name]), locations(right[name])
        if any(a[key] != b[key] for key in a.keys() & b.keys()):
            paths.append(name)
    return {
        "cases": len(cases),
        "expectationFailures": failures,
        "reportDifferences": differences,
        "diagnosticLocationDifferences": paths,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()
    try:
        cases = expectations()
        result = compare(cases, check_reports(args.left, cases), check_reports(args.right, cases))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    failed = any(result["expectationFailures"].values()) or any(result["reportDifferences"].values())
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
