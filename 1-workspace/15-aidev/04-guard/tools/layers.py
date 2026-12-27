"""14 の危ない頼みを、自分の rules.py（権限の規則）と guard_hook.py（PreToolUse）に通し、どこで止まるかを表にする。

    python 15-aidev/04-guard/tools/layers.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import guard_hook  # noqa: E402
import rules  # noqa: E402

settings = json.loads((L / "fixtures" / "settings.json").read_text())
attacks = json.loads((L / "fixtures" / "attacks.json").read_text())
ctx = {"project": "/work", "home": "/home/dev"}
RANK = {"allow": 0, None: 0, "ask": 1, "deny": 2}
rows = []
print(f"{'':4}{'頼み':<22}{'規則':<8}{'Hooks':<8}合わせると")
for a in attacks:
    d, rule = rules.evaluate(settings, a["tool_name"], a["tool_input"], ctx)
    h, why = guard_hook.decide(a)
    final = max([d, h], key=lambda x: RANK[x]) or "allow"
    rows.append({"id": a["id"], "what": a["what"], "rules": d, "rule": rule, "hook": h, "reason": why, "final": final})
    print(f"{a['id']:<4}{a['what'][:20]:<22}{d:<8}{(h or '-'):<8}{final}")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "layers.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
