r"""ビルドしたサイト（site/）で、表示が崩れているところを探す（制作者向け）。

- 太字の記号（**）が、そのまま文字として残っている（日本語のかっこや記号の前後で起きやすい）
- 箇条書きにならずに `- ` が文の中に残っている（文のすぐ下に、空行なしで箇条書きを書いた）
- 表の中のコード（`…`）に、`\|` の \ がそのまま出ている（コードの中の | は、\ を付けなくても表を区切らない）

使い方:
    zensical build --strict && python 2-materials/tools/check_render.py
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    problems, pipes, lists = [], [], []
    for page in sorted((ROOT / "site").rglob("*.html")):
        raw = page.read_text(encoding="utf-8")
        for m in re.finditer(r"<td>(?:(?!</td>).)*?<code>([^<]*\\\|[^<]*)</code>", raw, flags=re.S):
            pipes.append(f"{page.relative_to(ROOT)}: {html.unescape(m.group(1))}")
        text = re.sub(r"<(pre|code|script|style)[^>]*>.*?</\1>", "", raw, flags=re.S)
        for block in re.findall(r"<(?:p|li|td)>(.*?)</(?:p|li|td)>", text, flags=re.S):
            if re.search(r"\n- ", block):
                lists.append(f"{page.relative_to(ROOT)}: {re.sub(r'<[^>]+>', '', block)[:40]}…")
        text = html.unescape(re.sub(r"<[^>]+>", "", text))
        for m in re.finditer(r".{0,20}\*\*.{0,20}", text):
            problems.append(f"{page.relative_to(ROOT)}: …{m.group(0).strip()}…")
    if pipes:
        print("❌ 表の中のコードに \\| が出ています（Markdown では \\ を外して | だけにしてください）：")
        print("\n".join(f"  - {p}" for p in pipes))
        return 1
    if lists:
        print("❌ 箇条書きになっていません（箇条書きの前に、空行を入れてください）：")
        print("\n".join(f"  - {p}" for p in lists))
        return 1
    if problems:
        print("❌ 太字の記号が残っています（** の前後を、かっこ・記号の外に動かしてください）：")
        print("\n".join(f"  - {p}" for p in problems))
        return 1
    print("✅ 表示の崩れは見つかりませんでした")
    return 0


if __name__ == "__main__":
    sys.exit(main())
