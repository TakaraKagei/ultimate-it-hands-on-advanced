"""08-02 の実験：手元のイメージだけで、大きさ・入っている道具・秘密の残り方・署名を測る（ダウンロードはしない）。

    python 08-virt/02-image/tools/image_lab.py

作るイメージの名前は uitho-img- で始まり、最後に消す。docker save の tar は out/ に作り、調べたら消す。
秘密は練習用のにせもの（uitho-dummy-token-…）。本物の鍵は使わない。
"""

import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE.parent
OUT = L / "out"
TOKEN = "uitho-dummy-token-7f3a9c"
NAMES = ["fat", "slim", "leak-copy", "leak-arg", "multistage"]


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"{' '.join(cmd)}\n{r.stderr[-800:]}")
    return r.stdout


def build(name):
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(L / "builds" / name / "Dockerfile", d)
        shutil.copy(L / "app" / "app.py", d)
        (Path(d) / "secret.env").write_text(f"API_TOKEN={TOKEN}\n")
        cmd = ["docker", "build", "-q", "-t", f"uitho-img-{name}"]
        if name == "leak-arg":
            cmd += ["--build-arg", f"API_TOKEN={TOKEN}"]
        run(cmd + [d], env={**__import__("os").environ, "DOCKER_BUILDKIT": "0"})


BUILDX = [b for b in ("/opt/homebrew/lib/docker/cli-plugins/docker-buildx", "/usr/libexec/docker/cli-plugins/docker-buildx",
                      "/usr/local/lib/docker/cli-plugins/docker-buildx") if Path(b).exists()]


def build_secret_mount():
    """BuildKit の秘密のマウントで作る。buildx がなければ None。"""
    cmd = ["docker", "buildx"] if subprocess.run(["docker", "buildx", "version"], capture_output=True).returncode == 0 else BUILDX[:1]
    if not cmd:
        return None
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(L / "builds/secret-mount/Dockerfile", d)
        shutil.copy(L / "app/app.py", d)
        (Path(d) / "tok.txt").write_text(TOKEN)
        r = subprocess.run(cmd + ["build", "--secret", f"id=tok,src={d}/tok.txt", "--load", "-t", "uitho-img-secret-mount",
                                  "--progress=plain", d], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-800:])
        seen = [line.split(" ", 2)[-1] for line in r.stderr.splitlines() if "token の長さ" in line and "echo" not in line]
    return {"seen_in_build": seen[:1]}


def tools_in(image):
    script = ("for t in sh bash apt-get gcc make curl wget git perl ssh; do command -v $t >/dev/null 2>&1 && printf '%s ' $t; done; "
              "echo; dpkg-query -W -f '${Package}\\n' | wc -l; id -u")
    out = run(["docker", "run", "--rm", "--entrypoint", "sh", image, "-c", script]).splitlines()
    return {"tools": out[0].split(), "packages": int(out[1]), "uid": int(out[2])}


def save_and_search(image):
    tar = OUT / f"{image}.tar"
    run(["docker", "save", "-o", str(tar), image])
    found = []
    with tarfile.open(tar) as outer:
        manifest = json.load(outer.extractfile("manifest.json"))[0]
        for i, layer in enumerate(manifest["Layers"]):
            data = outer.extractfile(layer).read()
            with tarfile.open(fileobj=io.BytesIO(data)) as lt:
                for m in lt.getmembers():
                    name = m.name
                    hit = TOKEN.encode() in (lt.extractfile(m).read() if m.isfile() and m.size < 5_000_000 else b"")
                    if hit or ".wh." in name.rsplit("/", 1)[-1] and "secret" in name:
                        found.append({"layer": i, "path": name, "contains_token": hit})
        cfg = json.load(outer.extractfile(manifest["Config"]))
    size = tar.stat().st_size
    tar.unlink()
    hist = [h.get("created_by", "") for h in cfg.get("history", [])]
    return {"layers": len(manifest["Layers"]), "save_mb": round(size / 1e6, 1), "found_in_layers": found,
            "token_in_history": [h[-120:] for h in hist if TOKEN in h]}


def sign_demo():
    d = OUT / "sign"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir()
    run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "uitho-practice", "-f", str(d / "key")])
    digest = run(["docker", "image", "inspect", "--format", "{{.Id}}", "uitho-img-slim"]).strip()
    payload = d / "payload.txt"
    payload.write_text(f"image: uitho-img-slim\ndigest: {digest}\n")
    run(["ssh-keygen", "-Y", "sign", "-f", str(d / "key"), "-n", "uitho-image", str(payload)])
    pub = (d / "key.pub").read_text().split()
    (d / "allowed").write_text(f"ops@komorebi {pub[0]} {pub[1]}\n")

    def verify(p):
        r = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(d / "allowed"), "-I", "ops@komorebi", "-n", "uitho-image",
                            "-s", str(d / "payload.txt.sig")], stdin=open(p), capture_output=True, text=True)
        return r.returncode == 0, (r.stdout + r.stderr).strip()

    ok, msg = verify(payload)
    # 中身を1文字変えて作り直す → digest が変わる → 署名が合わない
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(L / "builds/slim/Dockerfile", t)
        (Path(t) / "app.py").write_text((L / "app/app.py").read_text().replace("true", "True"))
        run(["docker", "build", "-q", "-t", "uitho-img-slim-changed", t], env={**__import__("os").environ, "DOCKER_BUILDKIT": "0"})
    digest2 = run(["docker", "image", "inspect", "--format", "{{.Id}}", "uitho-img-slim-changed"]).strip()
    p2 = d / "payload2.txt"
    p2.write_text(f"image: uitho-img-slim\ndigest: {digest2}\n")
    ok2, msg2 = verify(p2)
    shutil.rmtree(d)
    return {"digest": digest, "verify_original": [ok, msg], "digest_changed": digest2, "verify_changed": [ok2, msg2[:160]]}


def dpkg_fixtures():
    status = run(["docker", "run", "--rm", "python:3.14-slim", "cat", "/var/lib/dpkg/status"])
    (L / "fixtures" / "dpkg_status_slim.txt").write_text(status)
    pairs = [("1.0", "1.0"), ("1.0", "1.0-1"), ("1.0-1", "1.0-2"), ("1.0~rc1", "1.0"), ("1.0~rc1", "1.0~rc2"), ("1.0~~", "1.0~"),
             ("1:0.9", "1.0"), ("0:1.0", "1.0"), ("2.0", "10.0"), ("1.2.3", "1.2.10"), ("1.0a", "1.0"), ("1.0+b1", "1.0"),
             ("1.0-1+deb13u1", "1.0-1"), ("1.0-1+deb13u1", "1.0-1+deb13u2"), ("3.0.15-1~deb13u1", "3.0.15-1"),
             ("2.41-12", "2.41-12+deb13u1"), ("1.0.0", "1.0"), ("1.a", "1.+"), ("1.0-0.1", "1.0-0"), ("5.2.37-2+b5", "5.2.37-2+b10"),
             ("1:2.3", "2:1.0"), ("1.0~beta", "1.0~alpha"), ("2.0-1", "2.0.0-1"), ("1.18.4", "1.18.4+dfsg"), ("0.9", "0.10"),
             ("1.0-1ubuntu1", "1.0-1"), ("2024a-1", "2024b-1"), ("7.88.1-10+deb12u5", "8.14.1-2"), ("1:1.2.13.dfsg-1", "1:1.3.dfsg-3"),
             ("252.30-1~deb12u2", "252.30-1")]
    script = "".join(f"dpkg --compare-versions '{a}' lt '{b}' && echo lt || (dpkg --compare-versions '{a}' eq '{b}' && echo eq || echo gt)\n"
                     for a, b in pairs)
    res = run(["docker", "run", "--rm", "-i", "uitho-lab", "sh"], input=script).split()
    (L / "fixtures" / "dpkg_compare.json").write_text(json.dumps([{"a": a, "b": b, "dpkg": r} for (a, b), r in zip(pairs, res)],
                                                                 ensure_ascii=False, indent=1) + "\n")
    return len(pairs), sum(1 for line in status.splitlines() if line.startswith("Package: "))


def main():
    OUT.mkdir(exist_ok=True)
    res = {"images": {}}
    for n in NAMES:
        print("build", n)
        build(n)
        size = int(run(["docker", "image", "inspect", "--format", "{{.Size}}", f"uitho-img-{n}"]))
        user = run(["docker", "image", "inspect", "--format", "{{.Config.User}}", f"uitho-img-{n}"]).strip()
        res["images"][n] = {"size_mb": round(size / 1e6, 1), "user": user or "（root）"}
    for n in ("fat", "slim"):
        res["images"][n].update(tools_in(f"uitho-img-{n}"))
    print("secret-mount")
    sm = build_secret_mount()
    if sm:
        res["images"]["secret-mount"] = sm
    for n in ("leak-copy", "leak-arg", "multistage") + (("secret-mount",) if sm else ()):
        print("save", n)
        res["images"][n].update(save_and_search(f"uitho-img-{n}"))
    print("sign")
    res["sign"] = sign_demo()
    print("dpkg")
    res["dpkg_pairs"], res["dpkg_packages_slim"] = dpkg_fixtures()
    for n in NAMES + ["slim-changed", "secret-mount"]:
        subprocess.run(["docker", "image", "rm", f"uitho-img-{n}"], capture_output=True)
    subprocess.run(["docker", "image", "prune", "-f", "--filter", "label!=keep"], capture_output=True) if "--prune" in sys.argv else None
    (OUT / "image.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
