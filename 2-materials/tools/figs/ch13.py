"""13章の図を作る。 python 2-materials/tools/figs/ch13.py [レッスン番号...]"""

import importlib.util
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/13-data/img"
ANS = ROOT / "2-materials/answers/advanced/data"
WS = ROOT / "1-workspace/13-data"


def _mod(path, name):
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 大きなデータを速く
def l001():
    b = json.loads((ANS / "A01-DATA-001/experiment/bench.json").read_text(encoding="utf-8"))
    cols = ["date", "store_id", "store_name", "category", "item_id", "qty", "price", "member_id"]
    need = {"date", "store_id", "qty", "price"}

    # 1. 行の形と列の形
    f = Fig(1000, 420, "CSV は行ごと、Parquet は列ごとに並ぶ。問いに要る列と行グループだけを読む")
    f.text(40, 70, "CSV：1 行に全部の列。8 月の 4 列だけほしくても、全部の行を読む", size=12, anchor="start", weight="bold")
    for i in range(6):
        y = 84 + i * 26
        f.rect(40, y, 400, 20, fill=C.CORAL_L, stroke=C.CORAL, rx=2)
        f.text(48, y + 15, "2026-08-…, 54, 店舗054, コーヒー, 32, 1, 460, …", size=9.5, anchor="start", color=C.GRAY_D)
    f.text(40, 262, "500 万行 → 243 MB を、頭から全部読んで解く", size=11, anchor="start", color=C.CORAL)
    f.text(500, 70, "Parquet：行グループ（10 万行）ごとに、列をまとめて置く", size=12, anchor="start", weight="bold")
    for g in range(6):
        y = 84 + g * 26
        f.text(560, y + 15, f"組 {g + 1}" if g < 5 else "…", size=9.5, anchor="end", color=C.GRAY_D)
        aug = g in (2, 3)
        for j, c in enumerate(cols):
            x = 568 + j * 50
            on = aug and c in need
            f.rect(x, y, 44, 20, fill=C.TEAL if on else (C.TEAL_L if c in need else C.WHITE), stroke=C.TEAL if c in need else C.GRAY, rx=2)
    for j, c in enumerate(cols):
        f.text(590 + j * 50, 252, c, size=8.5, color=C.TEAL if c in need else C.GRAY_D)
    f.note(500, 280, 460, 60, "各組の各列に、最小と最大が書いてある。8 月を含まない組は読まずに飛ばし、\n要らない列（白）も読まない。読む量は、列で 28%、組で 14%（50 組のうち 7 組）", size=10.5)
    f.note(40, 300, 420, 40, "読む量：243 MB の全部", size=10.5)
    f.text(500, 380, "500 万行 → 30.8 MB（zstd で圧縮）。読むのは、その一部だけ", size=11, anchor="start", color=C.TEAL)
    f.save(OUT / "fast-layout.svg", "CSVは行ごとに全部の列が並び、全部読む。Parquetは行グループごとに列がまとまり、要る4列と8月を含む組だけを読む")

    # 2. 速さとメモリ
    ways = b["ways"]
    f = Fig(1000, 470, "同じ問い（8 月の店舗の売上の上位 5 店）を 8 つのやり方で。時間は対数の目盛り")
    X = lambda ms: 300 + (math.log10(ms) - 0) / (math.log10(5000) - 0) * 420
    for t in (1, 10, 100, 1000):
        f.line(X(t), 60, X(t), 410, color=C.GRAY)
        f.text(X(t), 428, f"{t:,} ms", size=9.5, color=C.GRAY_D)
    f.text(870, 60, "増えたメモリ", size=11, weight="bold")
    for i, (name, ms, mem) in enumerate(ways):
        y = 72 + i * 42
        col = C.CORAL if "CSV" in name or "csv" in name else C.TEAL
        f.text(290, y + 19, name, size=11, anchor="end")
        f.rect(300, y + 4, max(3, X(ms) - 300), 24, fill=col, stroke=col, rx=3)
        f.text(X(ms) + 8, y + 21, f"{ms:,} ms", size=10.5, anchor="start")
        f.rect(820, y + 4, max(2, mem / 820 * 120), 24, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=3)
        f.text(830 + mem / 820 * 120, y + 21, f"{mem} MB", size=10.5, anchor="start")
    f.text(500, 458, "500 万行。速いものは 5 回測った最小。メモリはライブラリを読み込んだあとから増えた分。答えは 8 つとも同じ", size=10, color=C.GRAY_D)
    f.save(OUT / "fast-bench.svg", "Pythonのcsvは3.7秒でメモリはほぼ増えない。PolarsでCSVを全部読むと82msで802MB。Parquetにすると2〜10msで36〜77MB")

    # 3. 列ごとの大きさ
    f = Fig(1000, 360, "500 万行の Parquet の中身：列ごとの、圧縮後の大きさ")
    tot = sum(b["columns"].values())
    for i, (c, v) in enumerate(b["columns"].items()):
        y = 66 + i * 30
        col = C.TEAL if c in need else C.GRAY
        f.text(170, y + 17, c, size=11.5, anchor="end", color=C.TEAL if c in need else C.INK)
        w = max(2, v / tot * 900)
        f.rect(180, y + 3, w, 20, fill=col, stroke=col, rx=3)
        f.text(188 + w, y + 18, f"{v / 1e6:.2f} MB（{v / tot:.1%}）" if v > 1e5 else f"{v / 1e3:.1f} KB", size=10.5, anchor="start")
    f.note(560, 200, 400, 100, "date は日付の順に並んでいるので、同じ値が続き 7 KB に縮む。\nstore_name は文字でも、店舗の数（120）だけの辞書に\n置きかわるので、数の store_id とほぼ同じ大きさ。\n会員番号は、ばらばらの値なので縮みにくい", size=10.5)
    f.save(OUT / "fast-columns.svg", "列ごとの大きさは会員番号が34%で最大。日付は並んでいるので7KB。店舗名は文字でも店舗IDとほぼ同じ")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
