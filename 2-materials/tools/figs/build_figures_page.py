"""images.yml から「図について」のページ（00-start/figures.md）を作る。制作者向け。

    python 2-materials/tools/figs/build_figures_page.py
"""

import os
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from gen_image import MODEL, STYLE  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LESSONS = ROOT / "2-materials/lessons/advanced"
PAGE = LESSONS / "00-start/figures.md"

HEAD = f"""# 図について

上級編では、4種類の図を使っています（[上級の歩き方](01-guide.md)）。このページでは、そのうち**画像生成AIで作ったイメージ図**を、作ったときの指示（プロンプト）と一緒に、すべて公開します。

「AIが何をやっているかを理解する」のが、上級編の理念の1つです。AIに何を頼み、AIが何を返したかを、読む人が自分で確かめられるようにしています。

## 作り方

| 項目 | 内容 |
|---|---|
| 使ったAI | Google Cloud の Vertex AI の `{MODEL}` |
| 決まり | 文字を入れない。正確さが要る図（数値・構造・手順）には使わない |
| 確かめ方 | 制作者が1枚ずつ目で見て、文字が入っていないか、誤解を招かないかを確かめる。だめなら指示を直して作り直す |
| 加工 | まわりの余白を切り落とし、大きさを縮めて、WebP形式で保存した |

どの画像にも、次の「絵の雰囲気をそろえる指示」を、プロンプトの前に付けています。

```text
{STYLE.strip()}
```

!!! question "考えてみよう"

    下の画像とプロンプトを見比べてください。プロンプトに書いたのに絵にないもの、書いていないのに絵にあるものはありますか。
    画像生成AIは、指示を「そのとおりに描く」のではなく、学習した大量の絵から「ありそうな絵」を作ります。14章の「画像生成のしくみ」（任意）で、その中身を小さく作ります。

## 画像の一覧

"""


def main() -> None:
    items = yaml.safe_load((ROOT / "2-materials/tools/figs/images.yml").read_text(encoding="utf-8")) or []
    parts = [HEAD]
    for item in items:
        file = ROOT / item["file"]
        if not file.exists():
            continue
        rel = Path(os.path.relpath(file, PAGE.parent))
        where = file.relative_to(LESSONS).parts[0]
        parts.append(
            f"### {item['id']}\n\n"
            f"![{item['alt']}]({rel.as_posix()})\n\n"
            f"| 項目 | 内容 |\n|---|---|\n"
            f"| 使っている章 | {where} |\n"
            f"| 表している場面 | {item['alt']} |\n"
            f"| 作った日 | {item.get('created', '')} |\n\n"
            f"```text\n{item['prompt'].strip()}\n```\n\n"
        )
    PAGE.write_text("".join(parts).rstrip() + "\n", encoding="utf-8")
    print(f"{PAGE.relative_to(ROOT)} に {len(parts) - 1} 枚を書きました")


if __name__ == "__main__":
    main()
