"""A01-WEB-008-H1 模範解答：HTML から、画面読み上げや自動テストが見る「役割と名前」を計算し、問題を見つける。"""

from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
INTERESTING = {"button", "link", "textbox", "spinbutton", "checkbox", "radio", "combobox", "img", "heading", "status"}
INPUT_ROLES = {"checkbox": "checkbox", "radio": "radio", "number": "spinbutton", "submit": "button",
               "button": "button", "reset": "button", "hidden": None}


@dataclass
class Node:
    tag: str
    attrs: dict
    line: int
    children: list = field(default_factory=list)
    parent: "Node | None" = None


class _P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = Node("#root", {}, 0)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.getpos()[0], parent=self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.cur = self.cur.parent

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if data.strip() and self.cur.tag not in ("script", "style"):
            self.cur.children.append(data)


def parse(html):
    p = _P()
    p.feed(html)
    return p.root


def walk(node):
    for c in node.children:
        if isinstance(c, Node):
            yield c
            yield from walk(c)


def text_of(node):
    """中の文字。img は alt を文字として使う。"""
    out = []
    for c in node.children:
        if isinstance(c, str):
            out.append(c.strip())
        elif c.tag == "img":
            out.append(c.attrs.get("alt", "").strip())
        elif c.tag not in ("script", "style", "input", "select", "textarea"):
            out.append(text_of(c))
    return " ".join(x for x in out if x)


def role(node):
    if "role" in node.attrs:
        return node.attrs["role"]
    t = node.tag
    if t == "button":
        return "button"
    if t == "a" and "href" in node.attrs:
        return "link"
    if t == "input":
        return INPUT_ROLES.get(node.attrs.get("type", "text"), "textbox")
    if t == "textarea":
        return "textbox"
    if t == "select":
        return "combobox"
    if t == "img":
        return "presentation" if node.attrs.get("alt") == "" else "img"
    if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return "heading"
    return None


def name(node, root):
    """役割に対する名前（よく使う順だけ）。"""
    ids = {n.attrs["id"]: n for n in walk(root) if "id" in n.attrs}
    if node.attrs.get("aria-labelledby"):
        return " ".join(text_of(ids[i]) for i in node.attrs["aria-labelledby"].split() if i in ids).strip()
    if node.attrs.get("aria-label", "").strip():
        return node.attrs["aria-label"].strip()
    if node.tag in ("input", "select", "textarea"):
        nid = node.attrs.get("id")
        for n in walk(root):
            if n.tag == "label" and nid and n.attrs.get("for") == nid:
                return text_of(n)
        p = node.parent
        while p is not None:
            if p.tag == "label":
                return text_of(p)
            p = p.parent
    if node.tag == "img":
        return node.attrs.get("alt", "").strip()
    if role(node) in ("button", "link", "heading", "status") or node.tag == "button":
        t = text_of(node)
        if t:
            return t
    return (node.attrs.get("title") or node.attrs.get("placeholder") or "").strip()


def tree(html):
    """(役割, 名前, Node) のリスト（文書の順）。"""
    root = parse(html)
    return [(role(n), name(n, root), n) for n in walk(root) if role(n) in INTERESTING]


def audit(html):
    """(コード, 行) のリスト。"""
    root = parse(html)
    out = []
    html_el = next((n for n in walk(root) if n.tag == "html"), None)
    if html_el is None or not html_el.attrs.get("lang"):
        out.append(("missing-lang", html_el.line if html_el else 1))
    seen, last_h = {}, 0
    for n in walk(root):
        r = role(n)
        if "id" in n.attrs:
            if n.attrs["id"] in seen:
                out.append(("duplicate-id", n.line))
            seen[n.attrs["id"]] = n
        if n.tag == "img" and "alt" not in n.attrs:
            out.append(("img-no-alt", n.line))
        if r == "button" and not name(n, root):
            out.append(("button-no-name", n.line))
        if r in ("textbox", "spinbutton", "combobox", "checkbox", "radio"):
            has_label = any(n.attrs.get(k) for k in ("aria-label", "aria-labelledby")) or \
                name(n, root) not in ("", n.attrs.get("placeholder", "").strip(), n.attrs.get("title", "").strip())
            if not has_label:
                out.append(("placeholder-only-label" if n.attrs.get("placeholder") else "input-no-label", n.line))
        if "onclick" in n.attrs and r is None and n.tag in ("div", "span", "li", "p", "td") and "tabindex" not in n.attrs:
            out.append(("click-on-noninteractive", n.line))
        ti = n.attrs.get("tabindex", "")
        if ti.lstrip("-").isdigit() and int(ti) > 0:
            out.append(("positive-tabindex", n.line))
        if r == "heading":
            level = int(n.tag[1])
            if last_h and level > last_h + 1:
                out.append(("heading-skip", n.line))
            last_h = level
    return out
