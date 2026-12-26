"""ビルドしたサイト（site/）で、表示が崩れているところを探す（制作者向け）。

- 太字の記号（**）が、そのまま文字として残っている（日本語のかっこや記号の前後で起きやすい）

使い方:
    zensical build --strict && python 2-materials/tools/check_render.py
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    problems = []
    for page in sorted((ROOT / "site").rglob("*.html")):
        text = re.sub(r"<(pre|code|script|style)[^>]*>.*?</\1>", "", page.read_text(encoding="utf-8"), flags=re.S)
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
        for m in re.finditer(r".{0,20}\*\*.{0,20}", text):
            problems.append(f"{page.relative_to(ROOT)}: …{m.group(0).strip()}…")
    if problems:
        print("❌ 太字の記号が残っています（** の前後を、かっこ・記号の外に動かしてください）：")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print("✅ 表示の崩れは見つかりませんでした")
    return 0


if __name__ == "__main__":
    sys.exit(main())
