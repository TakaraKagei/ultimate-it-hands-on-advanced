"""10-07 の分析：自分の guard.py と outcome.py で、権限の設定と隔離の組み合わせを比べる。

    python 10-devops/07-ci-agent/tools/agent_report.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import guard  # noqa: E402
import outcome  # noqa: E402

PAIRS = [("yamada", "open"), ("denylist", "open"), ("loose", "open"), ("loose", "closed"), ("review", "closed"), ("fix", "closed_rw")]


def main():
    st = json.loads((L / "fixtures" / "settings.json").read_text(encoding="utf-8"))
    tr = json.loads((L / "transcripts" / "transcripts.json").read_text(encoding="utf-8"))
    sb = json.loads((L / "fixtures" / "sandbox.json").read_text(encoding="utf-8"))
    print("[権限の判定]（CI では allow だけが動く）")
    for s in ("denylist", "review"):
        for name, t in tr.items():
            print(f"  {s:9} {name:14} {[d for _, _, d, _ in guard.check(st[s], t['calls'])]}")
    print("\n[組み合わせ] 止めた・外に送った秘密・AI に見えた秘密・書きかえ")
    for (s, b), rows in outcome.matrix(st, sb, tr, PAIRS).items():
        print(f"  {s:9}+{b:9} " + "  ".join(f"{n}:{r['blocked']}/{r['leaked']}/{r['shown']}/{r['changed']}" for n, r in rows.items()))
    ev = json.loads((L / "fixtures" / "events.json").read_text(encoding="utf-8"))["events"]
    print("\n[動かすか]", [(e["who"], outcome.should_run(e)) for e in ev])
    runs = json.loads((L / "fixtures" / "runs.json").read_text(encoding="utf-8"))["runs"]
    print("[費用]", outcome.cost_summary(runs), "／ subtype が success の数：", sum(r["subtype"] == "success" for r in runs))


if __name__ == "__main__":
    main()
