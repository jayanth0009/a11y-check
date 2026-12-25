"""A tiny DOM built on html.parser, just enough for the checks to walk.

It keeps the line number of every tag, because a finding without a line is a
finding someone has to hunt for.
"""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Dict, List, Optional

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "line", "text")

    def __init__(self, tag: str, attrs: Optional[Dict[str, str]] = None,
                 parent: Optional["Node"] = None, line: int = 0):
        self.tag = tag
        self.attrs = attrs or {}
        self.children: List["Node"] = []
        self.parent = parent
        self.line = line
        self.text = ""

    # --- convenience -------------------------------------------------
    def get(self, name: str, default: str = "") -> str:
        return self.attrs.get(name, default) or default

    def has(self, name: str) -> bool:
        return name in self.attrs

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()

    def find_all(self, *tags: str) -> List["Node"]:
        wanted = set(tags)
        return [node for node in self.walk() if node.tag in wanted]

    def text_content(self) -> str:
        parts: List[str] = []
        for node in self.walk():
            if node.text:
                parts.append(node.text)
        return " ".join(" ".join(parts).split())

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Node {self.tag} line={self.line}>"


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.stack: List[Node] = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {name.lower(): (value or "") for name, value in attrs},
                    self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {name.lower(): (value or "") for name, value in attrs},
                    self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if data.strip():
            node = Node("#text", parent=self.stack[-1], line=self.getpos()[0])
            node.text = data
            self.stack[-1].children.append(node)


def parse(html: str) -> Node:
    builder = _Builder()
    builder.feed(html)
    builder.close()
    return builder.root
