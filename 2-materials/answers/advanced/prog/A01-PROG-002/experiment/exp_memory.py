"""ホストで動かす：実験室のコンテナで inside.py を動かし、メモリの上限つきのコンテナでも試して memory.json に書く。"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
REPO = f"{ROOT}:/repo:ro"
out = subprocess.run(["docker", "run", "--rm", "-v", REPO, "uitho-lab", "python3",
                      "/repo/2-materials/answers/advanced/prog/A01-PROG-002/experiment/inside.py"],
                     capture_output=True, text=True)
if out.returncode:
    raise SystemExit(out.stderr[-3000:])
d = json.loads([x for x in out.stdout.splitlines() if x.startswith("JSON:")][0][5:])

# メモリの上限 300MB のコンテナで、全部読む・少しずつ読む
script = ("cp -r /repo/1-workspace/04-prog/02-memory /tmp/w && "
          "cp /repo/2-materials/answers/advanced/prog/A01-PROG-002/stream.py /tmp/w && cd /tmp/w && "
          "python3 tools/make_log.py 1000000 >/dev/null && python3 tools/memwatch.py {} --no-trace")
for mod in ("load_all", "stream"):
    r = subprocess.run(["docker", "run", "--rm", "-v", REPO, "uitho-lab", "sh", "-c", script.format(mod)],
                       capture_output=True, text=True, check=True)
    d[f"run_{mod}"] = r.stdout.strip().splitlines()[-1]
d["limit"] = {}
for mod in ("load_all", "stream"):
    name = f"uitho-mem-{mod}"
    r = subprocess.run(["docker", "run", "--name", name, "--memory", "300m", "--memory-swap", "300m", "-v", REPO,
                        "uitho-lab", "sh", "-c", script.format(mod)], capture_output=True, text=True)
    oom = subprocess.run(["docker", "inspect", "-f", "{{.State.OOMKilled}}", name], capture_output=True,
                         text=True).stdout.strip()
    subprocess.run(["docker", "rm", name], capture_output=True)
    d["limit"][mod] = {"exit": r.returncode, "oom_killed": oom == "true",
                       "last": (r.stdout.strip().splitlines() or [""])[-1]}
(HERE / "memory.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print(json.dumps(d, ensure_ascii=False, indent=1))
