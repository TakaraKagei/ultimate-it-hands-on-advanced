"""毎晩の集計（作り物）。40 店の売上を集計して、レポートを書く。

ふるまいは、環境変数 UITHO_MODE で変えられる（実験のため）：
  ok    … ふつうに集計する（1 秒ほど）
  fail  … 途中で失敗して、終了コード 1 で終わる
  hog   … メモリを 300 MB ほど使ってしまう（バグのまね）
  hang  … 終わらない（相手のサーバーが返事をしないまね）
  etc   … /etc にファイルを書こうとする（してはいけないこと）
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
mode = os.environ.get("UITHO_MODE", "ok")
print(f"nightly: 始めます（mode={mode}、user={os.getuid()}）", flush=True)

secret = None
cred = os.environ.get("CREDENTIALS_DIRECTORY")
if cred and Path(cred, "db").exists():
    secret = Path(cred, "db").read_text().strip()
    print("nightly: DB のパスワードを、資格情報のファイルから読みました", flush=True)
elif os.environ.get("DB_PASSWORD"):
    secret = os.environ["DB_PASSWORD"]
    print("nightly: DB のパスワードを、環境変数から読みました", flush=True)

if mode == "fail":
    print("nightly: 店 17 のデータが読めません", file=sys.stderr, flush=True)
    sys.exit(1)
if mode == "hog":
    hog = []
    for i in range(30):
        hog.append(bytearray(10 * 1024 * 1024))
        time.sleep(0.05)
    print(f"nightly: {len(hog) * 10} MB を使いました", flush=True)
if mode == "hang":
    while True:
        time.sleep(1)
if mode == "etc":
    try:
        Path("/etc/uitho-nightly.conf").write_text("written by nightly\n")
        print("nightly: /etc に書けてしまいました", flush=True)
    except OSError as e:
        print(f"nightly: /etc に書けません：{e.strerror}", file=sys.stderr, flush=True)
        sys.exit(1)

totals = {}
with open(HERE / "data" / "sales.csv") as f:
    for row in csv.DictReader(f):
        totals[row["store"]] = totals.get(row["store"], 0) + int(row["sales"])
time.sleep(1)
out = Path(os.environ.get("STATE_DIRECTORY", "/var/lib/uitho"))
out.mkdir(parents=True, exist_ok=True)
(out / "report.json").write_text(json.dumps({"stores": len(totals), "total": sum(totals.values())}))
print(f"nightly: {len(totals)} 店、合計 {sum(totals.values()):,} 円を {out}/report.json に書きました", flush=True)
