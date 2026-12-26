"""依存を入れる手順のかわり（教材用）。キャッシュがあれば写すだけ、なければ時間をかけて作る。

    python fake_build.py <lockfile> <cache_dir>
"""

import hashlib
import shutil
import sys
import time
from pathlib import Path

lock, cache = Path(sys.argv[1]), Path(sys.argv[2])
key = "deps-" + hashlib.sha256(lock.read_bytes()).hexdigest()[:16]
hit = cache / key
t = time.perf_counter()
if hit.exists():
    shutil.copytree(hit, "/tmp/deps")
    state = "hit"
else:
    time.sleep(15)  # ダウンロードと組み立てのかわり
    Path("/tmp/deps").mkdir()
    (Path("/tmp/deps") / "built.txt").write_text(lock.read_text())
    shutil.copytree("/tmp/deps", hit)
    state = "miss"
print(f'{{"key": "{key}", "cache": "{state}", "seconds": {time.perf_counter() - t:.2f}}}')
