"""Render findings as one self-contained HTML page."""
from __future__ import annotations

import datetime as _dt
import html
from typing import Dict, List, Tuple

from .rules import ERROR, RULES, Finding

CSS = """
:root { --ink:#101828; --muted:#667085; --line:#e4e7ec; --good:#067647; --warn:#b54708; --bad:#b42318; --blue:#175cd3; }
* { box-sizing:border-box; }
body { margin:0; padding:40px 44px 56px; max-width:1120px; color:var(--ink); background:#fff;
       font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; }
h1 { font-size:26px; margin:0 0 4px; letter-spacing:-0.01em; }
h2 { font-size:17px; margin:34px 0 10px; letter-spacing:-0.01em; }
.sub { color:var(--muted); font-size:13px; margin-bottom:24px; }
.sub code { background:#f2f4f7; padding:1px 5px; border-radius:4px; }
.cards { display:flex; gap:12px; flex-wrap:wrap; margin-bottom:8px; }
.card { border:1px solid var(--line); border-radius:10px; padding:12px 18px; min-width:150px; }
.card .label { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; }
.card .value { font-size:26px; font-weight:650; }
.errors .value { color:var(--bad); } .warnings .value { color:var(--warn); }
.clean .value { color:var(--good); }
table { border-collapse:collapse; width:100%; font-size:14px; }
th,td { text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
th { font-size:11px; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; }
td.num,th.num { text-align:right; font-variant-numeric:tabular-nums; }
.mono { font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12.5px; }
.pill { display:inline-block; font-size:11px; padding:1px 8px; border-radius:10px; text-transform:uppercase; letter-spacing:.04em; }
.pill.error { background:#fef3f2; color:var(--bad); }
.pill.warning { background:#fffaeb; color:var(--warn); }
.rule { border-top:1px solid var(--line); padding:14px 0 4px; }
.rule h3 { font-size:15px; margin:0 0 2px; }
.rule .meta { color:var(--muted); font-size:12.5px; margin-bottom:8px; }
.rule .fix { font-size:13.5px; color:var(--ink); margin:8px 0 4px; }
.finding { display:grid; grid-template-columns:210px 1fr; gap:12px; padding:6px 0; font-size:13.5px; }
.finding .where { color:var(--muted); font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12px; }
pre { margin:6px 0 0; padding:8px 10px; background:#f9fafb; border:1px solid var(--line); border-radius:6px;
      font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; font-size:12px; overflow-x:auto; }
footer { margin-top:34px; color:var(--muted); font-size:12px; }
"""


def _counts(findings: List[Finding]) -> Dict[str, int]:
    counts = {ERROR: 0, "warning": 0}
    for finding in findings:
        counts[finding.rule.severity] += 1
    return counts


def render(results: List[Tuple[str, List[Finding]]], generated_at: str | None = None) -> str:
    all_findings = [finding for _, findings in results for finding in findings]
    counts = _counts(all_findings)
    rules_hit = {finding.rule.id for finding in all_findings}
    stamp = generated_at or _dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<title>Accessibility report</title>", f"<style>{CSS}</style></head><body>",
        "<h1>Accessibility report</h1>",
        (f"<div class='sub'>{len(results)} page(s) scanned &middot; {len(RULES)} rules &middot; "
         f"{len(rules_hit)} rule(s) triggered &middot; generated {html.escape(stamp)}</div>"),
        "<div class='cards'>",
        f"<div class='card errors'><div class='label'>Errors</div><div class='value'>{counts[ERROR]}</div></div>",
        f"<div class='card warnings'><div class='label'>Warnings</div><div class='value'>{counts['warning']}</div></div>",
        f"<div class='card'><div class='label'>Pages</div><div class='value'>{len(results)}</div></div>",
        (f"<div class='card clean'><div class='label'>Rules with no findings</div>"
         f"<div class='value'>{len(RULES) - len(rules_hit)}</div></div>"),
        "</div>",
    ]

    parts.append("<h2>Pages</h2><table><thead><tr><th>file</th><th class='num'>errors</th>"
                 "<th class='num'>warnings</th></tr></thead><tbody>")
    for path, findings in results:
        page_counts = _counts(findings)
        parts.append(f"<tr><td class='mono'>{html.escape(path)}</td>"
                     f"<td class='num'>{page_counts[ERROR]}</td><td class='num'>{page_counts['warning']}</td></tr>")
    parts.append("</tbody></table>")

    parts.append("<h2>Findings</h2>")
    if not all_findings:
        parts.append("<p>Nothing to fix in these pages.</p>")
    for rule_id, rule in RULES.items():
        matched = [finding for finding in all_findings if finding.rule.id == rule_id]
        if not matched:
            continue
        parts.append(
            f"<div class='rule'><h3>{html.escape(rule.title)} "
            f"<span class='pill {rule.severity}'>{rule.severity}</span></h3>"
            f"<div class='meta'>{html.escape(rule_id)} &middot; WCAG {html.escape(rule.wcag)} &middot; "
            f"{len(matched)} finding(s)</div>")
        for finding in matched:
            parts.append(
                f"<div class='finding'><div class='where'>{html.escape(finding.path)}:{finding.line}</div>"
                f"<div>{html.escape(finding.detail)}"
                + (f"<pre>{html.escape(finding.snippet)}</pre>" if finding.snippet else "")
                + "</div></div>")
        parts.append(f"<div class='fix'><b>How to fix:</b> {html.escape(rule.fix)}</div></div>")

    parts.append("<footer>Static checks only. This reads the HTML source: it does not run JavaScript, "
                 "compute rendered colours or contrast, or prove WCAG conformance. Rules that fire on "
                 "healthy pages get switched off, so the set is deliberately small.</footer>")
    parts.append("</body></html>")
    return "\n".join(parts)
