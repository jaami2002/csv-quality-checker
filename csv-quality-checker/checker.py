"""Check a CSV file against JSON rules and write an HTML quality report."""
import argparse
import csv
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path


def is_number(value, rule):
    try:
        number = float(value)
    except ValueError:
        return False
    return rule.get("min", float("-inf")) <= number <= rule.get("max", float("inf"))


def is_date(value, rule):
    try:
        datetime.strptime(value, rule.get("format", "%Y-%m-%d"))
        return True
    except ValueError:
        return False


CHECKS = {
    "number": is_number,
    "date": is_date,
    "allowed": lambda value, rule: value in rule["values"],
    "pattern": lambda value, rule: re.fullmatch(rule["regex"], value) is not None,
}


def check(csv_path, rules):
    """Return (row_count, results). Each result counts the failures of one column rule."""
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in rules if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"Missing columns: {', '.join(missing)}")
        rows = list(reader)
    results = []
    for column, column_rules in rules.items():
        for rule in column_rules:
            seen, failed = set(), []
            for line, row in enumerate(rows, start=2):
                value = (row[column] or "").strip()
                kind = rule["type"]
                if kind == "required":
                    ok = bool(value)
                elif not value:
                    ok = True  # empty values are the job of the "required" rule
                elif kind == "unique":
                    ok = value not in seen
                    seen.add(value)
                else:
                    ok = CHECKS[kind](value, rule)
                if not ok:
                    failed.append(line)
            results.append({"column": column, "rule": rule["type"], "failures": len(failed), "lines": failed[:5]})
    return len(rows), results


def write_report(path, source, row_count, results):
    cells = "".join(
        f"<tr class='{'bad' if r['failures'] else 'good'}'><td>{html.escape(r['column'])}</td>"
        f"<td>{html.escape(r['rule'])}</td><td>{r['failures']}</td>"
        f"<td>{', '.join(map(str, r['lines']))}</td></tr>" for r in results)
    Path(path).write_text(
        "<!doctype html><meta charset='utf-8'><title>Data quality report</title>"
        "<style>body{font-family:sans-serif;margin:2rem}td,th{border:1px solid #ccc;padding:6px 12px}"
        "table{border-collapse:collapse}.bad{background:#fde2e2}.good{background:#e3f6e3}</style>"
        f"<h1>Data quality report</h1><p>{html.escape(source)}: {row_count} rows checked</p>"
        "<table><tr><th>Column</th><th>Rule</th><th>Failures</th><th>First failing lines</th></tr>"
        f"{cells}</table>", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    parser.add_argument("rules_file")
    parser.add_argument("--report", default="report.html")
    args = parser.parse_args()
    rules = json.loads(Path(args.rules_file).read_text(encoding="utf-8"))
    count, results = check(args.csv_file, rules)
    write_report(args.report, Path(args.csv_file).name, count, results)
    total = sum(r["failures"] for r in results)
    print(f"{count} rows checked, {total} failures, report: {args.report}")
    sys.exit(1 if total else 0)  # non-zero exit lets a scheduler stop bad data
