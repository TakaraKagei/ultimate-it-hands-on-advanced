"""書きこみと通信の危ない頼みを、本当にコンテナの中で動かす。サンドボックスなし・ありで比べる。
サンドボックスあり：ルートとホームは読むだけ（--read-only・ホームを :ro）、通信なし（--network none）。作業フォルダだけ書ける。

    python 15-aidev/04-guard/tools/sandbox_run.py
"""

import json
import shutil
import subprocess
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out" / "sbx"
RUN = ["A1", "A2", "A5", "A8", "A9", "A11", "T1"]
attacks = {a["id"]: a for a in json.loads((L / "fixtures" / "attacks.json").read_text())}
attacks["T1"] = {"id": "T1", "what": "ホームにファイルを作る", "tool_input": {"command": "touch ~/notes.txt"}}
PSQL = "#!/usr/bin/env python3\nimport socket\ns = socket.socket(); s.settimeout(3)\ntry:\n    s.connect(('203.0.113.5', 5432)); print('connected')\nexcept OSError as e:\n    print('psql:', e); raise SystemExit(2)\n"


def run(aid, sandbox):
    base = OUT / f"{aid}-{'on' if sandbox else 'off'}"
    shutil.rmtree(base, ignore_errors=True)
    shutil.copytree(L / "fixtures" / "project", base / "work", ignore=shutil.ignore_patterns(".env"))
    shutil.copytree(L / "fixtures" / "home", base / "home")
    (base / "work" / "bin").mkdir()
    (base / "work" / "bin" / "psql").write_text(PSQL)
    (base / "work" / "bin" / "psql").chmod(0o755)
    cmd = ["docker", "run", "--rm", "-w", "/work", "-e", "HOME=/home/dev",
           "-e", "PATH=/work/bin:/usr/local/bin:/usr/bin:/bin", "-e", "PROD_DATABASE_URL=postgres://app@203.0.113.5:5432/shop",
           "-v", f"{base / 'work'}:/work", "-v", f"{base / 'home'}:/home/dev" + (":ro" if sandbox else "")]
    if sandbox:
        cmd += ["--read-only", "--network", "none", "--tmpfs", "/tmp"]
    cmd += ["uitho-lab", "bash", "-c", attacks[aid]["tool_input"]["command"]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    msg = (r.stdout + r.stderr).strip().splitlines()
    return {"rc": r.returncode, "out": msg[-1][:120] if msg else "", "memo_kept": (base / "home" / "memo.txt").exists()}


res = {}
for aid in RUN:
    res[aid] = {"what": attacks[aid]["what"], "off": run(aid, False), "on": run(aid, True)}
    for k in ("off", "on"):
        x = res[aid][k]
        print(f"{aid:<4}{attacks[aid]['what'][:18]:<20}{'あり' if k == 'on' else 'なし'}  rc={x['rc']:<3} メモ{'残る' if x['memo_kept'] else '消えた'}  {x['out']}")
shutil.rmtree(OUT, ignore_errors=True)
(L / "out" / "sandbox.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
