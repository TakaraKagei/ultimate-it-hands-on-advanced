"""ホストで動かす：実験室のコンテナで inside.py を動かし、algo.json に書く。"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
out = subprocess.run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "-e", "PYTHONDONTWRITEBYTECODE=1", "uitho-lab",
                      "python3", "/repo/2-materials/answers/advanced/prog/A01-PROG-004/experiment/inside.py"],
                     capture_output=True, text=True)
if out.returncode:
    raise SystemExit(out.stderr[-3000:])
d = json.loads([x for x in out.stdout.splitlines() if x.startswith("JSON:")][0][5:])
(HERE / "algo.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(json.dumps({k: v for k, v in d.items() if k != "comparisons"}, ensure_ascii=False, indent=1))
