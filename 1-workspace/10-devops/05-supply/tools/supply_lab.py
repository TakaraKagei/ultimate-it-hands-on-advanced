"""10-05 の実験：ビルドした成果物に来歴を付けて署名し、すりかえの見本を作る。自分の環境の部品の一覧も記録する。

    python 10-devops/05-supply/tools/supply_lab.py

1. 手元の Python の仮想環境に入っている部品（名前・版・ライセンス・依存）を記録する（fixtures/packages.json）
2. コンテナの中で「CI のビルド」を 2 回動かし（同じ中身から同じ成果物ができるかも確かめる）、
   CI の鍵・開発者の手元の鍵・フォークのリポジトリで、来歴を作る
3. すりかえ（成果物の入れかえ・来歴の書きかえ）の見本を作り、fixtures/builds.json に書く
使うのは手元の python:3.14-slim だけ（ネットワークなし）。名前は uitho-sup- で始まり、最後に消す。
"""

import base64
import importlib.metadata as md
import json
import shutil
import subprocess
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
PY = "python:3.14-slim"
REPO = "https://github.com/komorebi/shop"
FORK = "https://github.com/attacker/shop"
BUILDER = "https://github.com/komorebi/shop/.github/workflows/release.yml@refs/heads/main"
COMMIT = "3f2c9a1e8d7b6c5a4f3e2d1c0b9a8f7e6d5c4b3a"


def sh(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-500:])
    return r.stdout.strip()


def inventory():
    out = []
    for d in md.distributions():
        m = d.metadata
        out.append({"name": m["Name"], "version": m["Version"], "license_expression": m.get("License-Expression"),
                    "license": (m.get("License") or "")[:80] or None,
                    "classifiers": [c for c in (m.get_all("Classifier") or []) if c.startswith("License ::")],
                    "requires": list(d.requires or [])})
    return sorted(out, key=lambda p: p["name"].lower())


def build(name, repo, builder, keyname):
    sh("docker", "run", "--rm", "--name", f"uitho-sup-{name}", "--network", "none", "-v", f"{L / 'app'}:/app:ro",
       "-v", f"{OUT}:/out", PY, "sh", "-c",
       f"[ -f /out/{keyname}.pem ] || openssl genpkey -algorithm ed25519 -out /out/{keyname}.pem; "
       f"python /app/build.py /out/{name} {repo} {COMMIT} {builder} /out/{keyname}.pem")
    d = OUT / name
    return {"artifact": base64.b64encode((d / "komorebi_shop-2.4.0.tar.gz").read_bytes()).decode(),
            "envelope": json.loads((d / "provenance.json").read_text()),
            "public_key": (d / "public.key").read_bytes().hex()}


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    pk = inventory()
    (L / "fixtures" / "packages.json").write_text(json.dumps(pk, ensure_ascii=False, indent=1) + "\n")
    try:
        b = {"ci": build("ci", REPO, BUILDER, "ci_key"), "ci_again": build("ci_again", REPO, BUILDER, "ci_key"),
             "laptop": build("laptop", REPO, "local://yamada-laptop", "laptop_key"),
             "fork": build("fork", FORK, BUILDER.replace("komorebi", "attacker"), "ci_key")}
    finally:
        ids = subprocess.run(["docker", "ps", "-aq", "--filter", "name=uitho-sup-"], capture_output=True, text=True).stdout.split()
        if ids:
            subprocess.run(["docker", "rm", "-f", *ids], capture_output=True)
    # すりかえの見本
    good = b["ci"]
    evil_art = base64.b64decode(good["artifact"]) + b"\n# backdoor"
    swapped = dict(good, artifact=base64.b64encode(evil_art).decode())
    st = json.loads(base64.b64decode(good["envelope"]["payload"]))
    import hashlib
    st["subject"][0]["digest"]["sha256"] = hashlib.sha256(evil_art).hexdigest()
    edited_env = dict(good["envelope"], payload=base64.b64encode(json.dumps(st, separators=(",", ":"), sort_keys=True).encode()).decode())
    edited = dict(good, artifact=base64.b64encode(evil_art).decode(), envelope=edited_env)
    cases = {"ci": good, "laptop": b["laptop"], "fork": b["fork"], "swapped_artifact": swapped, "edited_statement": edited}
    res = {"trusted_keys": {good["envelope"]["signatures"][0]["keyid"]: good["public_key"]},
           "reproducible": b["ci"]["artifact"] == b["ci_again"]["artifact"], "cases": cases,
           "expected": {"repository": REPO, "builder": BUILDER}}
    (L / "fixtures" / "builds.json").write_text(json.dumps(res, indent=1) + "\n")
    shutil.rmtree(OUT, ignore_errors=True)
    print("部品：", len(pk), "個 ／ 同じ中身から同じ成果物：", res["reproducible"])
    for c in cases:
        print(" ", c)


if __name__ == "__main__":
    main()
