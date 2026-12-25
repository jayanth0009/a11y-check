"""Command line entry point."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Tuple

from .report import render
from .rules import ERROR, Finding, check_html

SUFFIXES = {".html", ".htm"}


def collect(paths: List[str]) -> List[Path]:
    files: List[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.suffix.lower() in SUFFIXES))
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"no such file or directory: {raw}")
    return files


def scan(paths: List[str]) -> List[Tuple[str, List[Finding]]]:
    results = []
    for path in collect(paths):
        source = path.read_text(encoding="utf-8", errors="replace")
        results.append((str(path), check_html(source, str(path))))
    return results


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="a11ycheck",
        description="Check HTML files for a small set of accessibility problems.")
    parser.add_argument("paths", nargs="+", help="HTML files or directories to scan")
    parser.add_argument("--format", choices=["text", "json", "html"], default="text")
    parser.add_argument("--out", help="write the report here (html format)")
    parser.add_argument("--no-fail", action="store_true",
                        help="always exit 0, even when errors are found")
    args = parser.parse_args(argv)

    results = scan(args.paths)
    findings = [finding for _, page_findings in results for finding in page_findings]
    errors = sum(1 for finding in findings if finding.rule.severity == ERROR)
    warnings = len(findings) - errors

    if args.format == "html":
        page = render(results)
        if args.out:
            Path(args.out).write_text(page, encoding="utf-8")
            print(f"wrote {args.out}: {errors} errors, {warnings} warnings across {len(results)} page(s)")
        else:
            print(page)
    elif args.format == "json":
        payload = {
            "pages": len(results),
            "errors": errors,
            "warnings": warnings,
            "findings": [
                {"rule": finding.rule.id, "severity": finding.rule.severity, "wcag": finding.rule.wcag,
                 "file": finding.path, "line": finding.line, "detail": finding.detail}
                for finding in findings
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        for path, page_findings in results:
            print(f"{path}: {len(page_findings)} finding(s)")
            for finding in page_findings:
                print(f"  {finding.rule.severity:<7} {finding.rule.id:<15} line {finding.line:<4} {finding.detail}")
        print(f"\n{errors} error(s), {warnings} warning(s) in {len(results)} page(s)")

    return 1 if errors and not args.no_fail else 0
