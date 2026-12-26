"""山田さんのダッシュボードと、自分のダッシュボードを、HTML に書き出して確かめる。

    python 13-data/07-dashboard/tools/render.py
    → out/yamada.html と out/dashboard.html をブラウザで開いて、見比べる
"""

import math
import re
import sys
from html import escape
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import chartcheck as C  # noqa: E402
import dashboard as Dd  # noqa: E402

OUT = L / "out"


def draw(c):
    """山田さんの設計を、そのとおりに描く（よくない点もそのまま）。"""
    tc = c.get("text_color", "#000000")
    t = c["type"]
    head = f'<h3 style="color:{tc}">{escape(c["title"])}</h3>'
    if t == "text":
        return f'<p style="color:{tc};font-size:12px">{escape(c["title"])}</p>'
    if t == "kpi":
        return head + f'<div style="font-size:30px;font-weight:bold">{c["data"][0][1]:,}{escape(c["unit"])}</div>'
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="460" height="230">']
    data, cols = c["data"], c["colors"]
    if t == "bar":
        lo = c.get("y_min", 0)
        hi = max(v for _, v in data)
        for i, (n, v) in enumerate(data):
            hgt = (v - lo) / (hi - lo) * 180
            svg.append(f'<rect x="{20 + i * 62}" y="{200 - hgt:.1f}" width="44" height="{hgt:.1f}" fill="{cols[i % len(cols)]}"/>')
            svg.append(f'<text x="{42 + i * 62}" y="218" font-size="11" text-anchor="middle">{escape(n)}</text>')
    elif t == "pie":
        tot = sum(v for _, v in data)
        a = -math.pi / 2
        for i, (n, v) in enumerate(data):
            b = a + v / tot * 2 * math.pi
            x1, y1, x2, y2 = 230 + 100 * math.cos(a), 115 + 100 * math.sin(a), 230 + 100 * math.cos(b), 115 + 100 * math.sin(b)
            svg.append(f'<path d="M230,115 L{x1:.1f},{y1:.1f} A100,100 0 {int(b - a > math.pi)},1 {x2:.1f},{y2:.1f} Z" fill="{cols[i]}"/>')
            a = b
    elif t == "line":
        vals = [v for _, v in data]
        lo, hi = min(vals), max(vals)
        pts = " ".join(f"{20 + i / (len(vals) - 1) * 420:.1f},{200 - (v - lo) / (hi - lo) * 180:.1f}" for i, v in enumerate(vals))
        svg.append(f'<polyline points="{pts}" fill="none" stroke="{cols[0]}" stroke-width="2"/>')
        shifted = " ".join(f"{20 + i / (len(vals) - 1) * 420:.1f},{200 - ((v * (0.88 + 0.1 * math.sin(i / 3))) - lo) / (hi - lo) * 180:.1f}" for i, v in enumerate(vals))
        svg.append(f'<polyline points="{shifted}" fill="none" stroke="{cols[1]}" stroke-width="2"/>')
    svg.append("</svg>")
    return head + "".join(svg)


def main():
    OUT.mkdir(exist_ok=True)
    dash = C.load(L / "fixtures" / "yamada_dashboard.json")
    body = "".join(f'<div style="display:inline-block;vertical-align:top;margin:10px;width:470px">{draw(c)}</div>' for c in dash["charts"])
    (OUT / "yamada.html").write_text(f'<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><body style="font-family:sans-serif;background:{dash["background"]}">{body}</body></html>', encoding="utf-8")
    print("山田さんのダッシュボード：out/yamada.html")
    for cid, found in C.check_dashboard(dash).items():
        print(f"  {cid}：{', '.join(found)}")
    bar = next(c for c in dash["charts"] if c["id"] == "region_bar")
    print(f"  region_bar のうそつき係数：{C.lie_factor([v for _, v in bar['data']], bar['y_min']):.1f}")

    summary = Dd.load(L / "fixtures" / "summary.json")
    html = Dd.build(summary)
    (OUT / "dashboard.html").write_text(html, encoding="utf-8")
    print("\n自分のダッシュボード：out/dashboard.html")
    colors = sorted(set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', html)) | set(re.findall(r"color:(#[0-9A-Fa-f]{6})", html)))
    for col in colors:
        r = C.contrast_ratio(col, "#FFFFFF")
        print(f"  {col}：白との比 {r:.2f}{'' if r >= 4.5 else '（文字には使わない）'}")


if __name__ == "__main__":
    main()
