"""チームの道具を Plugin にまとめ、マーケットプレイスを作り、自分の決まりと公式の検証の両方で確かめる。

    python 15-aidev/06-team/tools/package.py
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import build_plugin as bp  # noqa: E402

out = L / "out" / "komorebi-marketplace"
shutil.rmtree(out, ignore_errors=True)
plugin = bp.build(L / "fixtures" / "assets", out / "plugins", "komorebi-team", "0.1.0",
                  "こもれび珈琲の開発チームの道具（守りの Hooks・在庫 MCP・確かめ係・報告書の書き方）", "こもれび珈琲 開発チーム")
bp.marketplace(out, "komorebi-tools", "こもれび珈琲 開発チーム", ["komorebi-team"], "こもれび珈琲の開発チームで共有する Plugin")
report = {}
for label, target in (("自分の Plugin", plugin), ("山田さんの Plugin", L / "fixtures" / "yamada-plugin")):
    mine = bp.validate(target)
    official = None
    if shutil.which("claude"):
        p = subprocess.run(["claude", "plugin", "validate", str(target)], capture_output=True, text=True, timeout=120)
        text = p.stdout + p.stderr
        official = {"rc": p.returncode, "result": [ln.strip() for ln in text.splitlines() if ln.strip().startswith(("✔", "✘ Validation"))][-1:],
                    "errors": [ln.strip()[2:] for ln in text.splitlines() if ln.strip().startswith("❯")
                               and "ICON" not in ln and "README" not in ln and "LICENSE" not in ln][:8]}
    report[label] = {"mine": mine, "official": official}
    print(f"\n== {label}（{target.name}）")
    for lv, code, msg in mine:
        print(f"  自分の決まり {lv:<7} {code:<26} {msg}")
    if official:
        print(f"  公式の検証：{official['result']}")
        for e in official["errors"]:
            print(f"    {e[:110]}")
if shutil.which("claude"):
    p = subprocess.run(["claude", "plugin", "validate", str(out)], capture_output=True, text=True, timeout=120)
    res = [ln.strip() for ln in (p.stdout + p.stderr).splitlines() if ln.strip().startswith(("✔", "✘ Validation"))][-1:]
    report["マーケットプレイス"] = {"official": {"rc": p.returncode, "result": res}}
    print("\n== マーケットプレイス：公式の検証", res)
mp = out / ".claude-plugin" / "marketplace.json"
print("\nmarketplace.json：", json.loads(mp.read_text())["plugins"])
(L / "out" / "package.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
