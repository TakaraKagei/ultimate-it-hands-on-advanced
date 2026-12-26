"""A01-AIML-005 の学習用の文章を作る。制作用。

この教材の中級編（CC BY 4.0）のレッスン本文から、コード・表・図・リンクを取り除いた文だけを集める。
中級編のリポジトリが、上級編のとなりのフォルダにある前提。
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
SRC = ROOT.parent / "ultimate-it-hands-on-intermediate/2-materials/lessons/intermediate"
OUT = ROOT / "1-workspace/14-aiml/05-tokenizer/data"


def clean(md: str) -> list[str]:
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)          # front matter
    md = re.sub(r"```.*?```", "", md, flags=re.S)                    # コード・図
    md = re.sub(r"<[^>]+>", "", md)                                   # HTML
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)                     # 画像
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)                 # リンクは文字だけ
    md = re.sub(r"`([^`]*)`", r"\1", md)                             # インラインのコードは中身だけ
    lines = []
    for line in md.splitlines():
        line = line.strip()
        if not line or line.startswith(("|", "#", "!!!", "<!--", "-->")):
            continue
        line = re.sub(r"^[-*] |^\d+\. ", "", line).replace("**", "").strip()
        if len(line) >= 15 and re.search(r"[ぁ-ん]", line):
            lines.append(line)
    return lines


def main() -> None:
    train, test = [], []
    for md in sorted(SRC.glob("*/0*.md")):
        lines = clean(md.read_text(encoding="utf-8"))
        (test if md.parent.name.startswith("17-") else train).extend(lines)
    OUT.mkdir(parents=True, exist_ok=True)
    # 全部の章から少しずつ取る（行を一定の間隔で選ぶ）
    step = max(1, sum(len(x) for x in train) // 60_000)
    t = "\n".join(train[::step])
    (OUT / "train.txt").write_text(t[: 60_000].rsplit("\n", 1)[0] + "\n", encoding="utf-8")
    (OUT / "test.txt").write_text("\n".join(test)[: 20_000].rsplit("\n", 1)[0] + "\n", encoding="utf-8")
    for name in ["train.txt", "test.txt"]:
        s = (OUT / name).read_text(encoding="utf-8")
        print(name, len(s), "文字", len(s.encode()), "バイト")


if __name__ == "__main__":
    main()
