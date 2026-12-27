"""自分の agent.py と tools.py で、まねのモデルにお店のテストを直させる。

    python 15-aidev/01-agent/tools/run_agent.py            # 筋書きどおりに直す
    python 15-aidev/01-agent/tools/run_agent.py --runaway  # 止まらないモデル
    python 15-aidev/01-agent/tools/run_agent.py --compare  # 結果を縮める・縮めないで、送る量を比べる
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import agent  # noqa: E402
import tools as T  # noqa: E402
from mock_model import RunawayModel, ScriptedModel  # noqa: E402

TASK = "お店のテストが落ちています。原因を調べて直してください。"


def once(model, limit, max_turns=20, show=True):
    with tempfile.TemporaryDirectory() as d:
        shop = Path(d) / "shop"
        shutil.copytree(L / "fixtures" / "shop", shop)
        log = agent.run(model, T.make_tools(shop, limit=limit), TASK, max_turns=max_turns)
        fixed = (shop / "price.py").read_text()
    if show:
        for i, m in enumerate(log["messages"]):
            if m["role"] == "assistant":
                for b in m["content"]:
                    if b["type"] == "text":
                        print(f"  AI：{b['text']}")
                    elif b["type"] == "tool_use":
                        print(f"  AI → 道具 {b['name']} {json.dumps(b['input'], ensure_ascii=False)[:70]}")
            elif isinstance(m["content"], list):
                for r in m["content"]:
                    mark = "エラー" if r.get("is_error") else "結果"
                    first = str(r.get("content", "")).strip().splitlines()[-1:] or [""]
                    print(f"     ← {mark}：{first[0][:70]}")
    return log, fixed


if "--runaway" in sys.argv:
    log, _ = once(RunawayModel(), 2000, max_turns=8, show=False)
    print(f"止まらないモデル：{log['turns']} 回で止めました（stop={log['stop']}）")
    print(f"  送った文字数：{log['requests']}")
elif "--compare" in sys.argv:
    out = {}
    for limit in (2000, 10**9):
        log, _ = once(ScriptedModel(), limit, show=False)
        key = "縮める（2000 文字）" if limit == 2000 else "縮めない"
        out[key] = log["requests"]
        print(f"{key:<12} 1 回ごとに送った文字数：{log['requests']}　合計 {sum(log['requests']):,}")
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
else:
    log, fixed = once(ScriptedModel(), 2000)
    print(f"\nstop={log['stop']}　回数 {log['turns']}　道具 {len(log['tool_calls'])} 回（エラー {sum(e for _, e in log['tool_calls'])} 回）")
    print(f"1 回ごとに送った文字数：{log['requests']}")
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "transcript.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
