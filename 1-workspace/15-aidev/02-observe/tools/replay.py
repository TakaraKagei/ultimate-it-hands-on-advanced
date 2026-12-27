"""記録しておいた Hooks の入力（fixtures/session.jsonl）を、1 つずつ自分の log_hook.py に渡す。
本物の Claude Code と同じように、標準入力に JSON を渡して、別のプロセスとして動かす。

    python 15-aidev/02-observe/tools/replay.py
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
log = L / "out" / "tools.jsonl"
log.parent.mkdir(exist_ok=True)
log.unlink(missing_ok=True)
events = (L / "fixtures" / "session.jsonl").read_text(encoding="utf-8").splitlines()
env = {**os.environ, "UITHO_HOOK_LOG": str(log)}
ms = []
for line in events:
    t = time.perf_counter()
    r = subprocess.run([sys.executable, str(L / "log_hook.py")], input=line, text=True, capture_output=True, env=env)
    ms.append((time.perf_counter() - t) * 1000)
    if r.returncode != 0:
        print(f"終了コード {r.returncode}：Claude Code は、これを失敗として扱う", r.stderr)
broken = subprocess.run([sys.executable, str(L / "log_hook.py")], input="{こわれた JSON", text=True, capture_output=True, env=env)
print(f"Hooks の入力 {len(events)} 個を記録しました（1 回あたり平均 {sum(ms) / len(ms):.0f} ミリ秒・最大 {max(ms):.0f} ミリ秒）")
print(f"こわれた入力を渡したときの終了コード：{broken.returncode}（0 なら、AI の作業を止めない）")
print(f"記録：{log.relative_to(L)}（{log.stat().st_size:,} バイト）")

import analyze  # noqa: E402

calls = analyze.pair(analyze.load(log))
cwd = json.loads(events[0])["cwd"]
print("\nAI がしたこと：")
for line in analyze.explain(calls):
    print("  " + line)
print("\n道具ごと：")
for tool, s in analyze.stats(calls).items():
    print(f"  {tool:<6} {s['calls']} 回（失敗 {s['failed']}）　合計 {s['ms'] / 1000:.2f} 秒")
print("\n気になるところ：")
for code, i, what in analyze.findings(calls, cwd):
    print(f"  {i:>2} 番目 {code:<24} {what}")
secret = "sk-test-abcdefgh12345678" in log.read_text()
print(f"\n鍵が記録に残ったか：{'残った' if secret else '残っていない'}")
(L / "out" / "overhead.json").write_text(json.dumps({"events": len(events), "mean_ms": sum(ms) / len(ms), "max_ms": max(ms)}))
