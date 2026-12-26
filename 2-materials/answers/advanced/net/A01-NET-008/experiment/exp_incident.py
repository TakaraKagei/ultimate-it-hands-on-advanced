"""03章08の、障害の記録と測定。Linux の実験室（uitho-lab）のコンテナを --privileged で動かす（4分ほど）。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-008/experiment/exp_incident.py [incident matrix]

incident は、1-workspace/03-net/08-incident/incident/ に、障害の記録（ログとパケット）を書く。
matrix は、incident.json に、設定ごとの時間を書く。
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
INC = "/repo/1-workspace/03-net/08-incident/incident"


def docker(*args, rw=False):
    vol = f"{ROOT}:/repo" + ("" if rw else ":ro")
    r = subprocess.run(["docker", "run", "--rm", "--privileged", "-v", vol, "uitho-lab", "python3",
                        "/repo/2-materials/answers/advanced/net/A01-NET-008/experiment/inside.py", *args],
                       capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(1)
    return r.stdout


def main(*sections):
    sections = sections or ("incident", "matrix")
    if "incident" in sections:
        docker("incident", INC, rw=True)
        print("記録を書きました")
    if "matrix" in sections:
        out = json.loads(docker("matrix").strip().splitlines()[-1])
        (HERE / "incident.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        for k, v in out.items():
            print(k, v)


if __name__ == "__main__":
    main(*sys.argv[1:])
