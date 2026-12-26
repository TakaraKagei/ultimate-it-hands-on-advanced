"""ホストで動かす：実験室のコンテナで inside.py を動かし、profile.json に書く。"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
out = subprocess.run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
                      "/repo/2-materials/answers/advanced/prog/A01-PROG-001/experiment/inside.py"],
                     capture_output=True, text=True)
if out.returncode:
    raise SystemExit(out.stderr[-3000:])
for line in out.stdout.splitlines():
    if line.startswith("JSON:"):
        d = json.loads(line[5:])
        (HERE / "profile.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print({k: v for k, v in d.items() if k != "folded_1ms"})
