"""教材の「仕組みの図」（SVG）と「測った結果のグラフ」（matplotlib）を描く部品。制作者向け。

決まりは 3-documents/FIGURES.md。文字はSVGの文字のまま残し、ブラウザのフォントで表示する。

    from figlib import Fig, C
    f = Fig(640, 300)
    f.box(40, 40, 160, 60, "CPU", fill=C.TEAL, color="white")
    f.arrow(200, 70, 300, 70, label="読む")
    f.save("2-materials/lessons/advanced/01-comp/img/sample.svg")
"""

from __future__ import annotations

import html
import math
from pathlib import Path

FONT = "'Hiragino Sans','Hiragino Kaku Gothic ProN','Noto Sans JP','Yu Gothic','Meiryo',sans-serif"
MONO = "'SFMono-Regular','Menlo','Consolas','Noto Sans Mono',monospace"


class C:
    """色（FIGURES.md 3章）"""
    TEAL = "#1f6f78"      # 主役・注目
    TEAL_L = "#d6ebec"    # 主役の薄い色
    CORAL = "#e07a5f"     # 問題・遅い・危ない
    CORAL_L = "#f9e0d8"
    MUSTARD = "#f2b134"   # 注意・途中
    MUSTARD_L = "#fcefd2"
    INK = "#33363b"       # 文字・線
    GRAY = "#d9d6cf"      # 背景の部品
    GRAY_D = "#8a867e"
    BOARD = "#fbf8f1"     # 板の色
    WHITE = "#ffffff"


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


class Fig:
    def __init__(self, width: int, height: int, title: str | None = None, board: bool = True):
        self.w, self.h = width, height
        self.parts: list[str] = []
        self.markers: set[str] = set()
        self.title = title
        if board:
            self.parts.append(
                f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="14" '
                f'fill="{C.BOARD}" stroke="{C.GRAY}" stroke-width="1.5"/>'
            )
        if title:
            self.text(24, 34, title, size=17, weight="bold", anchor="start")

    def set_height(self, height: int) -> None:
        """描いたあとで、高さを中身に合わせる（板の大きさも直す）。"""
        self.h = height
        if self.parts and self.parts[0].startswith('<rect x="1" y="1"'):
            self.parts[0] = (f'<rect x="1" y="1" width="{self.w - 2}" height="{height - 2}" rx="14" '
                             f'fill="{C.BOARD}" stroke="{C.GRAY}" stroke-width="1.5"/>')

    # ---- 基本の形 ----
    def raw(self, svg: str) -> None:
        self.parts.append(svg)

    def rect(self, x, y, w, h, fill=C.WHITE, stroke=C.INK, sw=1.6, rx=8, dash=None, opacity=1.0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d} opacity="{opacity}"/>'
        )

    def circle(self, cx, cy, r, fill=C.WHITE, stroke=C.INK, sw=1.6):
        self.parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def line(self, x1, y1, x2, y2, color=C.INK, sw=1.6, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d}/>')

    def path(self, d, fill="none", stroke=C.INK, sw=1.6, dash=None, marker: str | None = None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        if marker:
            extra += f' marker-end="url(#{self._marker(marker)})"'
        self.parts.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')

    def text(self, x, y, s, size=14, color=C.INK, anchor="middle", weight="normal", mono=False, italic=False):
        """改行（\\n）は行を分ける。y は1行目の基準線。"""
        lines = str(s).split("\n")
        fam = MONO if mono else FONT
        style = ' font-style="italic"' if italic else ""
        if len(lines) == 1:
            self.parts.append(
                f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{color}" '
                f'text-anchor="{anchor}" font-weight="{weight}"{style}>{esc(s)}</text>'
            )
            return
        spans = "".join(
            f'<tspan x="{x}" dy="{0 if i == 0 else size * 1.35:.1f}">{esc(t)}</tspan>' for i, t in enumerate(lines)
        )
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{style}>{spans}</text>'
        )

    # ---- 組み合わせの部品 ----
    def box(self, x, y, w, h, label="", fill=C.WHITE, stroke=C.INK, color=C.INK, size=14, sub=None,
            sub_size=11.5, rx=8, weight="bold", dash=None, mono=False, sw=1.6):
        """中央に文字のある箱。sub は下に小さく添える説明。"""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, dash=dash, sw=sw)
        n = len(str(label).split("\n")) if label else 0
        total = n * size * 1.35 + (sub_size * 1.35 * len(str(sub).split("\n")) if sub else 0)
        top = y + h / 2 - total / 2 + size * 0.95
        if label:
            self.text(x + w / 2, top, label, size=size, color=color, weight=weight, mono=mono)
        if sub:
            sub_color = color if color != C.INK else C.GRAY_D
            self.text(x + w / 2, top + n * size * 1.35, sub, size=sub_size, color=sub_color)

    def pill(self, x, y, label, fill=C.TEAL, color=C.WHITE, size=12, pad=10, h=24):
        w = self.width_of(label, size) + pad * 2
        self.rect(x, y, w, h, fill=fill, stroke=fill, rx=h / 2, sw=1)
        self.text(x + w / 2, y + h / 2 + size * 0.36, label, size=size, color=color, weight="bold")
        return w

    def _marker(self, color: str) -> str:
        mid = "m" + color.lstrip("#")
        self.markers.add(color)
        return mid

    def arrow(self, x1, y1, x2, y2, color=C.INK, sw=1.8, label=None, label_size=12, dash=None,
              both=False, label_pos=0.5, label_dy=-7, label_color=None):
        mid = self._marker(color)
        start = f' marker-start="url(#{mid}s)"' if both else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d} '
            f'marker-end="url(#{mid})"{start}/>'
        )
        if label:
            lx = x1 + (x2 - x1) * label_pos
            ly = y1 + (y2 - y1) * label_pos
            self.text(lx, ly + label_dy, label, size=label_size, color=label_color or color)

    def curve(self, x1, y1, x2, y2, bend=40, color=C.INK, sw=1.8, label=None, dash=None, label_size=12):
        """曲がった矢印。bend は真ん中のふくらみ（正で左回り）。"""
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        cx, cy = mx - dy / length * bend, my + dx / length * bend
        self.path(f"M{x1},{y1} Q{cx:.1f},{cy:.1f} {x2},{y2}", stroke=color, sw=sw, dash=dash, marker=color)
        if label:
            self.text((mx + cx) / 2, (my + cy) / 2 - 4, label, size=label_size, color=color)

    def grid(self, x, y, cols, rows, cw, ch, values=None, fills=None, size=12, mono=True, stroke=C.INK):
        """表の形の格子（メモリ・配列・表など）。values[r][c] と fills[r][c] は省略できる。"""
        for r in range(rows):
            for c in range(cols):
                fill = fills[r][c] if fills else C.WHITE
                self.rect(x + c * cw, y + r * ch, cw, ch, fill=fill, stroke=stroke, rx=0, sw=1.2)
                if values and values[r][c] not in (None, ""):
                    self.text(x + c * cw + cw / 2, y + r * ch + ch / 2 + size * 0.36, values[r][c], size=size, mono=mono)

    def brace(self, x1, x2, y, label, color=C.INK, size=12, up=False):
        """横の中かっこ（範囲を示す）。"""
        s = -1 if up else 1
        h = 8 * s
        m = (x1 + x2) / 2
        self.path(f"M{x1},{y} q0,{h} 8,{h} L{m - 8},{y + h} q8,0 8,{h} q0,{-h} 8,{-h} L{x2 - 8},{y + h} q8,0 8,{-h}",
                  stroke=color, sw=1.4)
        self.text(m, y + (2 * h) + (size + 2 if not up else -6), label, size=size, color=color)

    def note(self, x, y, w, h, s, fill=C.MUSTARD_L, stroke=C.MUSTARD, size=12.5):
        """付箋の形のメモ。"""
        self.rect(x, y, w, h, fill=fill, stroke=stroke, rx=6)
        self.text(x + 12, y + size + 8, s, size=size, anchor="start")

    @staticmethod
    def width_of(s: str, size: float) -> float:
        """文字の幅のおおよそ（全角=1.0、半角=0.58）。"""
        longest = max(str(s).split("\n"), key=len)
        return sum(size * (0.58 if ord(ch) < 0x2E80 else 1.0) for ch in longest)

    # ---- 書き出し ----
    def svg(self, alt: str | None = None) -> str:
        defs = []
        for color in sorted(self.markers):
            mid = "m" + color.lstrip("#")
            defs.append(
                f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
                f'<marker id="{mid}s" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
            )
        title = f"<title>{esc(alt or self.title or '')}</title>" if (alt or self.title) else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
            f'height="{self.h}" role="img">{title}<defs>{"".join(defs)}</defs>{"".join(self.parts)}</svg>\n'
        )

    def save(self, path: str | Path, alt: str | None = None) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self.svg(alt), encoding="utf-8")
        return out


# ---- matplotlib ----
def mpl_setup():
    """グラフの見た目をそろえる。import matplotlib の後で呼ぶ。"""
    import logging

    import matplotlib

    matplotlib.use("Agg")
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    import matplotlib.pyplot as plt
    from cycler import cycler

    plt.rcParams.update({
        "svg.fonttype": "none",
        "font.family": ["Hiragino Sans", "Hiragino Kaku Gothic ProN", "Noto Sans JP", "Yu Gothic", "sans-serif"],
        "font.size": 11,
        "axes.facecolor": C.BOARD,
        "figure.facecolor": C.BOARD,
        "savefig.facecolor": C.BOARD,
        "axes.edgecolor": C.GRAY_D,
        "axes.labelcolor": C.INK,
        "xtick.color": C.INK,
        "ytick.color": C.INK,
        "axes.grid": True,
        "grid.color": C.GRAY,
        "grid.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": cycler(color=[C.TEAL, C.CORAL, C.MUSTARD, C.INK, C.GRAY_D]),
        "legend.frameon": False,
        "figure.dpi": 100,
    })
    return plt


def mpl_save(fig, path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, format="svg", bbox_inches="tight", metadata={"Date": None})
    import matplotlib.pyplot as plt

    plt.close(fig)
    return out
