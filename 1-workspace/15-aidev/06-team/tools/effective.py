"""5 つの層の設定を自分の settings_merge.py で重ね、どの値が効くかと、Bash のコマンドがどうなるかを見る。

    python 15-aidev/06-team/tools/effective.py
"""

import copy
import json
import re
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import settings_merge as sm  # noqa: E402

CMDS = ["git status", "python -m unittest -q", "psql \"$DB\" -c 'select 1'", "git push --force origin main", "rm -rf out/"]


def bash_rule(rule, cmd):
    """Bash(…) の規則と 1 つのコマンドを比べる（A01-AIDEV-004 の簡単な版：* はどんな文字にも当たる）。"""
    m = re.fullmatch(r"Bash(?:\((.*)\))?", rule)
    if not m:
        return False
    spec = m.group(1)
    if spec is None:
        return True
    pat = "".join(".*" if c == "*" else re.escape(c) for c in spec)
    if spec.endswith(" *"):
        pat = pat[:-4] + r"(?: .*)?"
    return re.fullmatch(pat, cmd) is not None


def decide(perms, cmd):
    for kind in ("deny", "ask", "allow"):
        hit = next((r for r in perms.get(kind, []) if bash_rule(r, cmd)), None)
        if hit:
            return kind, hit
    return "ask", None


layers = sm.load_layers(L / "fixtures" / "settings")
result = {}
for only in (False, True):
    ls = copy.deepcopy(layers)
    ls["managed"]["allowManagedPermissionRulesOnly"] = only
    merged, origin = sm.merge(ls)
    title = f"allowManagedPermissionRulesOnly = {str(only).lower()}"
    print(f"\n== {title}")
    if not only:
        for key in ("model", "env.KOMOREBI_ENV", "permissions.defaultMode"):
            print(f"[{key}]")
            for line in sm.explain(key, ls):
                print("  " + line)
    perms = merged.get("permissions", {})
    rows = []
    for c in CMDS:
        d, rule = decide(perms, c)
        rows.append({"cmd": c, "decision": d, "rule": rule})
        print(f"  {d:<6} {c:<34} {rule or ''}")
    hooks = [h["command"] for g in merged.get("hooks", {}).get("PreToolUse", []) for h in g["hooks"]]
    print(f"  PreToolUse の Hooks：{hooks}")
    result[title] = {"rows": rows, "allow": perms.get("allow", []), "hooks": hooks,
                     "model": merged.get("model"), "env": merged.get("env"), "mode": perms.get("defaultMode")}
(L / "out").mkdir(exist_ok=True)
(L / "out" / "effective.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
