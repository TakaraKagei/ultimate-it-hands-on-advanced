"""教材のイメージ図（イラスト）を、画像生成AIで作る。制作者だけが使う道具（学習者は使わない）。

使い方：
    export UITHO_IMAGE_PROJECT=（Google Cloud のプロジェクトID）   # リポジトリには書かない
    python 2-materials/tools/figs/gen_image.py <画像のID> [<画像のID> ...]
    python 2-materials/tools/figs/gen_image.py --all-missing

画像の一覧は 2-materials/tools/figs/images.yml。1枚ごとに、使ったモデル・プロンプト・作った日を残し、
教材の「図について」のページで公開する（AIが何をしたかを、読む人が確かめられるようにする）。
料金：Gemini 2.5 Flash Image は 1024×1024 の画像1枚で約 $0.039（2026-12-25 の公式の価格表）。
"""

import argparse
import base64
import datetime
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
LIST = Path(__file__).with_name("images.yml")
MODEL = "gemini-2.5-flash-image"
STYLE = (
    "A warm, friendly flat editorial illustration with soft shapes and a subtle paper grain. "
    "Palette: cream background, deep teal, coral, mustard yellow and charcoal. "
    "Simple stylized characters with small dot eyes, no realistic faces. "
    "Absolutely no text, letters, numbers, labels, logos or watermarks anywhere in the image. "
)


def token() -> str:
    return subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True).stdout.strip()


def generate(prompt: str, aspect: str) -> bytes:
    project = os.environ["UITHO_IMAGE_PROJECT"]
    url = (f"https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/"
           f"publishers/google/models/{MODEL}:generateContent")
    body = {
        "contents": [{"role": "user", "parts": [{"text": STYLE + prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}},
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
    for wait in (0, 20, 40, 80, 160):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=180) as res:
                data = json.load(res)
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            print(f"  混んでいます（429）。{wait * 2 or 20}秒待ってやり直します")
    else:
        raise RuntimeError("何度やり直しても 429 でした。時間をおいて実行してください")
    for part in data["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            return base64.b64decode(part["inlineData"]["data"])
    raise RuntimeError(f"画像が返りませんでした：{json.dumps(data)[:300]}")


def trim(img: Image.Image, pad: float = 0.04) -> Image.Image:
    """まわりの、背景の色だけの余白を切り落とす（上下左右に少し余白を残す）。"""
    from PIL import ImageChops

    bg = Image.new("RGB", img.size, img.getpixel((2, 2)))
    diff = ImageChops.difference(img, bg).convert("L").point(lambda v: 255 if v > 28 else 0)
    box = diff.getbbox()
    if not box:
        return img
    px, py = round(img.width * pad), round(img.height * pad)
    l, t, r, b = box
    return img.crop((max(0, l - px), max(0, t - py), min(img.width, r + px), min(img.height, b + py)))


def save(raw: bytes, out: Path, width: int = 1280) -> None:
    img = trim(Image.open(io.BytesIO(raw)).convert("RGB"))
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "WEBP", quality=82, method=6)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all-missing", action="store_true")
    ap.add_argument("--force", action="store_true", help="すでにあっても作り直す")
    a = ap.parse_args()
    items = yaml.safe_load(LIST.read_text(encoding="utf-8")) or []
    todo = [i for i in items if i["id"] in a.ids or (a.all_missing and not (ROOT / i["file"]).exists())]
    for item in todo:
        out = ROOT / item["file"]
        if out.exists() and not a.force:
            print(f"あります（--force で作り直す）：{item['file']}")
            continue
        raw = generate(item["prompt"], item.get("aspect", "16:9"))
        save(raw, out)
        item["model"], item["created"] = MODEL, datetime.date.today().isoformat()
        LIST.write_text(yaml.safe_dump(items, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
        if log := os.environ.get("UITHO_IMAGE_LOG"):  # 費用の記録（リポジトリの外に置く）
            with open(log, "a", encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {MODEL} {item['id']}\n")
        print(f"作りました：{item['file']}（{out.stat().st_size // 1024} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
