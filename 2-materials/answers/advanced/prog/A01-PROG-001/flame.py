"""フレームグラフ（A01-PROG-001-H2 の模範解答）。"""

import html
from collections import Counter


def parse_folded(text):
    counts = Counter()
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        stack, _, n = line.rpartition(" ")
        if not stack:
            raise ValueError(f"形がちがう：{line!r}")
        counts[tuple(stack.split(";"))] += int(n)
    return counts


def layout(counts):
    """四角のリスト {"name", "depth", "x", "width"}。x と width はサンプルの数で、子は名前の順に並べる。"""
    rects = []

    def place(prefix_stacks, depth, x):
        groups = {}
        for st, n in prefix_stacks:
            if len(st) > depth:
                groups.setdefault(st[depth], []).append((st, n))
        for name in sorted(groups):
            width = sum(n for _, n in groups[name])
            rects.append({"name": name, "depth": depth, "x": x, "width": width})
            place(groups[name], depth + 1, x)
            x += width

    place(list(counts.items()), 0, 0)
    return rects


def to_svg(rects, width=1000, row=18):
    total = sum(r["width"] for r in rects if r["depth"] == 0) or 1
    depth = max((r["depth"] for r in rects), default=0) + 1
    h = depth * row
    scale = width / total
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" font-family="sans-serif" font-size="11">']
    for r in rects:
        x, w = r["x"] * scale, r["width"] * scale
        y = h - (r["depth"] + 1) * row
        name = html.escape(r["name"])
        pct = 100 * r["width"] / total
        hue = 20 + (sum(map(ord, r["name"])) % 40)
        out.append(f'<g><title>{name}（{r["width"]}回、{pct:.1f}%）</title>'
                   f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{row - 1}" fill="hsl({hue},80%,60%)"/>')
        if w > 40:
            out.append(f'<text x="{x + 3:.2f}" y="{y + row - 5}">{name[: int(w / 7)]}</text>')
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)
