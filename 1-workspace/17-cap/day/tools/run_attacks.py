"""自分の security/attacks.py で、AI の最初の案と、自分の app/members_api.py を攻めてみる（127.0.0.1 だけ）。

    python 17-cap/day/tools/run_attacks.py
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
sys.path.insert(0, str(L / "tools"))
import ai_members_api  # noqa: E402
from attack_env import attack_env  # noqa: E402
from security.attacks import ATTACKS  # noqa: E402

STRIDE = {"idor": "I 情報の漏えい", "mass_assign": "T 改ざん・E 権限の昇格", "negative_redeem": "T 改ざん",
          "sqli": "I 情報の漏えい", "traversal": "I 情報の漏えい", "leak": "I 情報の漏えい"}
targets = {"AI の最初の案": ai_members_api.make_members_server}
try:
    from app.members_api import make_members_server
    targets["自分の案"] = make_members_server
except ImportError:
    print("（app/members_api.py がまだないので、AI の案だけを攻めます）")

out = {}
print(f"  {'攻め方':<16} {'STRIDE':<18}" + "".join(f"{n:<14}" for n in targets))
results = {n: {} for n in targets}
for name, fn in targets.items():
    for a, attack in ATTACKS.items():
        with attack_env(fn) as env:
            results[name][a] = bool(attack(env))
for a in ATTACKS:
    print(f"  {a:<16} {STRIDE[a]:<18}" + "".join(f"{'× 通った' if results[n][a] else '○ 防いだ':<14}" for n in targets))
for n in targets:
    print(f"\n{n}：{sum(results[n].values())} / {len(ATTACKS)} の攻め方が通った")
(L / "out").mkdir(exist_ok=True)
(L / "out" / "attacks.json").write_text(json.dumps(results, ensure_ascii=False))
