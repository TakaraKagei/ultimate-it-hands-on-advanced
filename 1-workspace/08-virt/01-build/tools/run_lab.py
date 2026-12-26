"""ホストで動かす：uitho-lab を --privileged で起動し、lab_ctr.py を root で動かす。
そのあと、docker の --memory・--cpus・--pids-limit が、コンテナの中の cgroup のどのファイルになるかを見る。

    python 08-virt/01-build/tools/run_lab.py

--privileged は、コンテナの中から名前空間・cgroup・マウントを作るために要る。Docker Desktop の Linux の中だけで動き、
ポートは開けない。終わるとコンテナは消える（--rm）。
"""

import json
import subprocess
import sys
from pathlib import Path

WS = Path(__file__).resolve().parents[3]
OUT = WS / "08-virt/01-build/out"
cmd = ["docker", "run", "--rm", "--privileged", "--name", "uitho-ctr-lab", "-v", f"{WS}:/work", "-w", "/work",
       "uitho-lab", "python3", "08-virt/01-build/tools/lab_ctr.py"]
if subprocess.run(cmd).returncode:
    sys.exit(1)
probe = ("cd /sys/fs/cgroup; for f in memory.max memory.swap.max cpu.max pids.max; do echo \"$f=$(cat $f)\"; done; "
         "echo \"nproc=$(nproc)\"; echo \"memtotal_kb=$(awk '/MemTotal/ {print $2}' /proc/meminfo)\"")
r = subprocess.run(["docker", "run", "--rm", "--name", "uitho-ctr-probe", "--memory", "64m", "--cpus", "0.2", "--pids-limit", "16",
                    "uitho-lab", "sh", "-c", probe], capture_output=True, text=True, check=True)
res = json.loads((OUT / "ctr.json").read_text())
res["docker_flags"] = {"flags": "--memory 64m --cpus 0.2 --pids-limit 16",
                       "inside": dict(line.split("=", 1) for line in r.stdout.strip().splitlines())}
r = subprocess.run(["docker", "run", "--rm", "--privileged", "--name", "uitho-ctr-pid1", "-v", f"{WS}:/work", "uitho-lab",
                    "sh", "/work/08-virt/01-build/tools/pid1.sh"], capture_output=True, text=True, check=True)
res["pid1"] = r.stdout.strip().splitlines()
r = subprocess.run(["docker", "run", "--rm", "--privileged", "--name", "uitho-ctr-mini", "-v", f"{WS}:/work", "uitho-lab",
                    "sh", "/work/08-virt/01-build/tools/mini_container.sh", "sh", "-c",
                    "hostname; echo pid=$$; cat /proc/self/cgroup; ls /work | wc -l; echo hi > /made-in-box; "
                    "python3 -c 'bytearray(100*1024*1024)'; echo rc=$?"], capture_output=True, text=True)
res["mini_container"] = (r.stdout + r.stderr).strip().splitlines()
(OUT / "ctr.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
print(res["docker_flags"], res["pid1"], res["mini_container"], sep="\n")
