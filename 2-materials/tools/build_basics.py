"""各レッスンの「まず基礎のおさらい」の表から、基礎の一覧（2-materials/lessons/basics/index.md）を作り直すスクリプト（制作者向け）。

- 2-materials/lessons/advanced/ の章フォルダを番号順に、レッスンをファイル名順に読む
- 「### まず基礎のおさらい」のすぐ下の表（| 基礎 | 中身 |）の行を集める
- 同じ「基礎」の名前が複数のページにあるときは、最初に出てきたページを載せる

使い方:
    python 2-materials/tools/build_basics.py
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "2-materials" / "lessons"
OUTPUT = DOCS / "basics" / "index.md"

HEADER = """# 基礎の一覧

上級編の各レッスンの「まず基礎のおさらい」をまとめたページです。レッスンを始める前に、その章の表を読んでみましょう。

- 自分の言葉で説明できない行があれば、[初級編](https://takarakagei.github.io/ultimate-it-hands-on/)・[中級編](https://takarakagei.github.io/ultimate-it-hands-on-intermediate/)の同じ分野で確かめてから進むと、つまずきにくくなります
- 上級の別の章で学ぶ基礎は、「（12 章）」のように章の番号を書いています

このページは `tools/build_basics.py` で自動で作っています。直接編集せず、各レッスンの表を直してください。
"""


def front_matter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    return yaml.safe_load(text.split("---", 2)[1]) or {}


def first_heading(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def rows_of(text: str) -> list[tuple[str, str]]:
    """「### まず基礎のおさらい」の下の表から、(基礎, 中身) を取り出す。"""
    if "### まず基礎のおさらい" not in text:
        return []
    out = []
    for line in text.split("### まず基礎のおさらい", 1)[1].lstrip("\n").splitlines():
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) < 2 or cells[0] in ("基礎", "") or set(cells[0]) <= set("-:"):
            continue
        out.append((cells[0], cells[1]))
    return out


def render() -> tuple[str, int]:
    """一覧の中身（Markdown）と行の数を返す。"""
    seen = set()
    parts = [HEADER]
    for chapter in sorted(p for p in (DOCS / "advanced").iterdir() if p.is_dir()):
        rows = []
        for lesson in sorted(chapter.glob("*.md")):
            if lesson.name == "index.md":
                continue
            meta = front_matter(lesson)
            link = f"[{meta.get('title', lesson.stem)}](../advanced/{chapter.name}/{lesson.name})"
            for name, body in rows_of(lesson.read_text(encoding="utf-8")):
                if name in seen:
                    continue
                seen.add(name)
                rows.append(f"| {name} | {body} | {link} |")
        if rows:
            parts.append(f"## {first_heading(chapter / 'index.md')}\n")
            parts.append("| 基礎 | 中身 | 使うページ |\n|---|---|---|\n" + "\n".join(rows) + "\n")
    return "\n".join(parts), len(seen)


def main() -> None:
    text, count = render()
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"{OUTPUT.relative_to(ROOT)} に {count} 行を書き出しました")


if __name__ == "__main__":
    main()
