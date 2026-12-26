"""ホストで動かす：実験室のコンテナで inside.py を動かし、realtime.json に書く。"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]

out = subprocess.run(["docker", "run", "--rm", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
                      "/repo/2-materials/answers/advanced/web/A01-WEB-006/experiment/inside.py"],
                     capture_output=True, text=True, check=True).stdout
for line in out.splitlines():
    if line.startswith("JSON:"):
        (HERE / "realtime.json").write_text(json.dumps(json.loads(line[5:]), ensure_ascii=False, indent=1) + "\n")
    else:
        print(line)
