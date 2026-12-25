"""The checks. Each one is narrow on purpose: a rule that fires on healthy pages
gets switched off, and a checker that gets switched off checks nothing.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .dom import Node, parse

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    severity: str
    wcag: str
    fix: str


@dataclass(frozen=True)
class Finding:
    rule: Rule
    path: str
    line: int
    detail: str
    snippet: str


RULES: Dict[str, Rule] = {rule.id: rule for rule in [
    Rule("img-alt", "Image without an alt attribute", ERROR, "1.1.1",
         'Add alt text that says what the image means, or alt="" if it is decorative.'),
    Rule("html-lang", "Page language is not declared", ERROR, "3.1.1",
         'Add lang to the html element, for example <html lang="en">.'),
    Rule("page-title", "Page has no title", ERROR, "2.4.2",
         "Add a <title> inside <head> that describes this page, not the whole site."),
    Rule("form-label", "Form control has no label", ERROR, "1.3.1, 3.3.2",
         "Wrap the control in a <label>, point a label's for at its id, or add aria-label."),
    Rule("button-name", "Button has no accessible name", ERROR, "4.1.2",
         "Put text inside the button, or add aria-label if it only contains an icon."),
    Rule("heading-skip", "Heading levels skip", WARNING, "1.3.1",
         "Keep heading levels in order; do not jump from h2 to h4."),
    Rule("link-text", "Link text does not describe its destination", WARNING, "2.4.4",
         "Name the destination in the link text instead of using click here or read more."),
    Rule("duplicate-id", "id used more than once", WARNING, "4.1.1",
         "Give each id a unique value; labels and aria references point at exactly one element."),
    Rule("positive-tabindex", "Positive tabindex changes the tab order", WARNING, "2.4.3",
         "Use tabindex=\"0\" or fix the DOM order instead of a positive number."),
]}

GENERIC_LINK_TEXT = {
    "click here", "here", "read more", "more", "link", "this", "this link",
    "learn more", "details", "go",
}

NON_TEXT_INPUTS = {"hidden", "submit", "button", "reset", "image"}


def _snippet(source: str, line: int, width: int = 120) -> str:
    lines = source.splitlines()
    if 1 <= line <= len(lines):
        text = lines[line - 1].strip()
        return text[:width] + ("..." if len(text) > width else "")
    return ""


def _add(findings: List[Finding], rule_id: str, path: str, node: Node, source: str, detail: str) -> None:
    findings.append(Finding(RULES[rule_id], path, node.line, detail, _snippet(source, node.line)))


def _has_accessible_name(node: Node) -> bool:
    if node.get("aria-label").strip() or node.get("aria-labelledby").strip() or node.get("title").strip():
        return True
    if node.text_content().strip():
        return True
    for child in node.find_all("img"):
        if child.get("alt").strip():
            return True
    return False


def _has_label(node: Node, label_targets: Dict[str, int]) -> bool:
    if node.get("aria-label").strip() or node.get("aria-labelledby").strip() or node.get("title").strip():
        return True
    node_id = node.get("id")
    if node_id and node_id in label_targets:
        return True
    return any(ancestor.tag == "label" for ancestor in node.ancestors())


def check_html(source: str, path: str = "page.html") -> List[Finding]:
    """Run every rule over one document."""
    root = parse(source)
    findings: List[Finding] = []

    # The document element and the title.
    html_nodes = root.find_all("html")
    if not html_nodes:
        findings.append(Finding(RULES["html-lang"], path, 1, "no <html> element at all",
                                _snippet(source, 1)))
    for node in html_nodes:
        if not node.get("lang").strip():
            _add(findings, "html-lang", path, node, source, "<html> has no lang attribute")

    titles = root.find_all("title")
    if not titles:
        findings.append(Finding(RULES["page-title"], path, 1, "no <title> element", _snippet(source, 1)))
    elif not titles[0].text_content().strip():
        _add(findings, "page-title", path, titles[0], source, "<title> is empty")

    # Images.
    for node in root.find_all("img"):
        if not node.has("alt"):
            _add(findings, "img-alt", path, node, source,
                 f'<img src="{node.get("src")}"> has no alt attribute')

    # Labels available to form controls.
    label_targets: Dict[str, int] = {}
    for label in root.find_all("label"):
        target = label.get("for").strip()
        if target:
            label_targets[target] = label_targets.get(target, 0) + 1

    for node in root.find_all("input", "select", "textarea"):
        if node.tag == "input" and node.get("type").lower() in NON_TEXT_INPUTS:
            continue
        if not _has_label(node, label_targets):
            _add(findings, "form-label", path, node, source,
                 f'<{node.tag} name="{node.get("name") or node.get("id") or "?"}"> has no label')

    # Buttons and links need a name a screen reader can say.
    for node in root.find_all("button"):
        if not _has_accessible_name(node):
            _add(findings, "button-name", path, node, source, "<button> has no text or aria-label")

    for node in root.find_all("a"):
        text = node.text_content().strip().lower()
        if not _has_accessible_name(node):
            _add(findings, "link-text", path, node, source,
                 f'<a href="{node.get("href") or "?"}"> has no text')
        elif text in GENERIC_LINK_TEXT:
            _add(findings, "link-text", path, node, source,
                 f'link text "{text}" does not say where it goes')

    # Heading order.
    previous = 0
    for node in root.find_all("h1", "h2", "h3", "h4", "h5", "h6"):
        level = int(node.tag[1])
        if previous and level > previous + 1:
            _add(findings, "heading-skip", path, node, source,
                 f"{node.tag} follows h{previous}")
        previous = level

    # ids that appear more than once.
    seen: Dict[str, List[Node]] = {}
    for node in root.walk():
        node_id = node.get("id").strip()
        if node_id:
            seen.setdefault(node_id, []).append(node)
    for node_id, nodes in seen.items():
        if len(nodes) > 1:
            for node in nodes[1:]:
                _add(findings, "duplicate-id", path, node, source,
                     f'id "{node_id}" is used {len(nodes)} times')

    # Positive tabindex.
    for node in root.walk():
        value = node.get("tabindex").strip()
        if value.isdigit() and int(value) > 0:
            _add(findings, "positive-tabindex", path, node, source,
                 f'tabindex="{value}" on <{node.tag}>')

    findings.sort(key=lambda finding: (finding.line, finding.rule.id))
    return findings


def summarise(findings: List[Finding]) -> Dict[str, int]:
    counts = {ERROR: 0, WARNING: 0}
    for finding in findings:
        counts[finding.rule.severity] += 1
    return counts
