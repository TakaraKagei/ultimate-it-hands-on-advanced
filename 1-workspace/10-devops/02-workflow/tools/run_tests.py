"""テストのファイルを順に動かし、ファイルごとの時間を JSON で出す（コンテナの中で使う）。

    python run_tests.py tests/test_a.py tests/test_b.py ...
"""

import json
import sys
import time
import unittest
from pathlib import Path

out = {}
for f in sys.argv[1:]:
    p = Path(f)
    sys.path.insert(0, str(p.parent))
    t = time.perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromName(p.stem)
    res = unittest.TextTestRunner(stream=open("/dev/null", "w")).run(suite)
    out[p.name] = {"seconds": round(time.perf_counter() - t, 2), "ok": res.wasSuccessful()}
print(json.dumps(out))
