"""03章03の図のための実験。Linux の実験室（uitho-lab）のコンテナの中で動かす（1分ほど）。

証明書と秘密鍵は、コンテナの中で作って捨てる。結果には、握手の公開されている部分のバイト列だけを残す。

    .venv/bin/python 2-materials/answers/advanced/net/A01-NET-003/experiment/exp_tls.py
"""

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]


def main():
    cmd = ["docker", "run", "--rm", "--cap-add", "NET_ADMIN", "-v", f"{ROOT}:/repo:ro", "uitho-lab", "python3",
           "/repo/2-materials/answers/advanced/net/A01-NET-003/experiment/inside.py"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:])
        raise SystemExit(1)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    (HERE / "tls.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in data.items():
        if k == "captures":
            for n, c in v.items():
                s = c["summary"]
                print(n, s["client_hello"], s["server_hello"])
                print("   c2s", s["c2s"])
                print("   s2c", s["s2c"])
        else:
            print(k, v)


if __name__ == "__main__":
    main()
