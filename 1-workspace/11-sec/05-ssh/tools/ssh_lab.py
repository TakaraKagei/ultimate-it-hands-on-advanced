"""11-05 の実験：SSH の証明書と踏み台を、Docker の中で試す。

    python 11-sec/05-ssh/tools/ssh_lab.py up      # 鍵と証明書を作り、踏み台・社内のサーバー・偽のサーバーを動かす
    python 11-sec/05-ssh/tools/ssh_lab.py run     # いろいろな人・証明書で入ってみる（結果は fixtures/）
    python 11-sec/05-ssh/tools/ssh_lab.py down    # コンテナ・ネットワーク・イメージを消す

外から届くのは踏み台だけ（127.0.0.1:2222）。偽のサーバーは 127.0.0.1:2223。鍵はすべて練習用で、out/ に作る（Git に入れない）。
"""

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

L = Path(__file__).resolve().parent.parent
OUT = L / "out"
FIX = L / "fixtures"
IMAGE, NET = "uitho-ssh-lab", "uitho-ssh-net"
HOSTS = {"bastion": {"publish": "127.0.0.1:2222:22", "principals": "bastion,127.0.0.1,localhost"},
         "app": {"publish": None, "principals": "app"},
         "rogue": {"publish": "127.0.0.1:2223:22", "principals": "127.0.0.1,localhost"}}


def sh(*cmd, check=True, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if check and r.returncode:
        raise SystemExit(f"失敗：{' '.join(cmd)}\n{r.stderr}")
    return r


def keygen(path, comment):
    sh("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", comment, "-f", str(path))


def sign(ca, pub, ident, principals, validity, serial, host=False, opts=()):
    args = ["ssh-keygen", "-q", "-s", str(ca), "-I", ident, "-n", principals, "-V", validity, "-z", str(serial)]
    args += ["-h"] if host else []
    for o in opts:
        args += ["-O", o]
    sh(*args, str(pub))
    return Path(str(pub).removesuffix(".pub") + "-cert.pub")


def host_dir(name):
    d = OUT / "hosts" / name
    (d / "principals").mkdir(parents=True, exist_ok=True)
    (d / "authorized_keys").mkdir(exist_ok=True)
    return d


def up():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "keys").mkdir(parents=True)
    k = OUT / "keys"
    for name, comment in [("user_ca", "komorebi-user-ca"), ("host_ca", "komorebi-host-ca"), ("evil_ca", "someone-else-ca"),
                          ("suzuki", "suzuki@laptop"), ("tanaka", "tanaka@laptop"), ("ishikawa", "ishikawa@old-laptop")]:
        keygen(k / name, comment)
    krl = OUT / "revoked.krl"
    sh("ssh-keygen", "-q", "-k", "-f", str(krl), "-s", str(k / "user_ca.pub"))
    for name, h in HOSTS.items():
        d = host_dir(name)
        keygen(d / "host_ed25519", f"{name}-host")
        ca = k / ("evil_ca" if name == "rogue" else "host_ca")
        sign(ca, d / "host_ed25519.pub", f"{name}-host", h["principals"], "-5m:+52w", 1, host=True)
        shutil.copy(k / "user_ca.pub", d / "user_ca.pub")
        shutil.copy(krl, d / "revoked.krl")
        (d / "principals" / "deploy").write_text("deploy\n")
        (d / "principals" / "jump").write_text("jump\n")
        legacy = (k / "ishikawa.pub").read_text()      # 昔、本人が自分で置いた公開鍵（辞めたあとも残っている）
        (d / "authorized_keys" / "deploy").write_text(legacy)
        (d / "authorized_keys" / "jump").write_text(legacy)
    (OUT / "known_hosts").write_text("@cert-authority * " + (k / "host_ca.pub").read_text())
    sh("docker", "build", "-q", "-t", IMAGE, str(L / "lab"))
    sh("docker", "network", "create", NET, check=False)
    for name, h in HOSTS.items():
        sh("docker", "rm", "-f", f"uitho-ssh-{name}", check=False)
        args = ["docker", "create", "--name", f"uitho-ssh-{name}", "--network", NET, "--network-alias", name,
                "--label", "project=uitho-cloud"]
        if h["publish"]:
            args += ["-p", h["publish"]]
        sh(*args, IMAGE)
        sh("docker", "cp", f"{OUT / 'hosts' / name}/.", f"uitho-ssh-{name}:/etc/ssh/lab")
        sh("docker", "start", f"uitho-ssh-{name}")
    time.sleep(2)
    print("動かした：踏み台 127.0.0.1:2222・社内のサーバー app（外からは届かない）・偽のサーバー 127.0.0.1:2223")


def config(key, cert=None, known=None, strict="yes"):
    known = known or OUT / "known_hosts"
    cfg = OUT / "ssh_config"
    cfg.write_text(f"""Host bastion
  HostName 127.0.0.1
  Port 2222
  User jump
Host app
  User deploy
  ProxyJump bastion
Host rogue
  HostName 127.0.0.1
  Port 2223
  User deploy
Host *
  IdentityFile {key}
  {'CertificateFile ' + str(cert) if cert else ''}
  IdentitiesOnly yes
  UserKnownHostsFile {known}
  StrictHostKeyChecking {strict}
  BatchMode yes
  ConnectTimeout 5
  LogLevel ERROR
""")
    return cfg


def ssh(cfg, *args):
    t = time.perf_counter()
    r = subprocess.run(["ssh", "-F", str(cfg), *args], capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "rc": r.returncode, "out": r.stdout.strip()[:120],
            "err": r.stderr.strip().splitlines()[-1][:160] if r.stderr.strip() else "", "seconds": round(time.perf_counter() - t, 2)}


def forward(cfg, dest):
    """踏み台に dest への転送（-W）を頼み、相手の最初の1行（SSH の名乗り）が届くかを見る。"""
    import select
    t = time.perf_counter()
    p = subprocess.Popen(["ssh", "-F", str(cfg), "-W", dest, "bastion"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    line = ""
    if select.select([p.stdout], [], [], 10)[0]:
        line = p.stdout.readline().strip()
    p.terminate()
    err = p.communicate(timeout=10)[1].strip()
    ok = line.startswith("SSH-")
    return {"ok": ok, "rc": 0 if ok else 1, "out": line[:60], "err": "" if ok else (err.splitlines() or [""])[-1][:160],
            "seconds": round(time.perf_counter() - t, 2)}


def push_krl(spec):
    """KRL を作り直して、踏み台と社内のサーバーに配る。"""
    k = OUT / "keys"
    (OUT / "krl.txt").write_text(spec)
    sh("ssh-keygen", "-q", "-k", "-f", str(OUT / "revoked.krl"), "-s", str(k / "user_ca.pub"), str(OUT / "krl.txt"))
    for name in ("bastion", "app"):
        sh("docker", "cp", str(OUT / "revoked.krl"), f"uitho-ssh-{name}:/etc/ssh/lab/revoked.krl")
        sh("docker", "exec", f"uitho-ssh-{name}", "chown", "root:root", "/etc/ssh/lab/revoked.krl")


def run():
    k = OUT / "keys"
    cmd = "echo OK $(whoami)@$(hostname)"
    res, certs = {}, {}

    def cert(name, user, principals, validity, serial, opts=()):
        src = k / f"{name}.pub"
        tmp = k / f"{name}-{serial}.pub"
        shutil.copy(src, tmp)
        c = sign(k / "user_ca", tmp, f"{user}@komorebi", principals, validity, serial, opts=opts)
        certs[c.name] = sh("ssh-keygen", "-L", "-f", str(c)).stdout
        return c

    res["ishikawa_legacy_key"] = ssh(config(k / "ishikawa"), "app", cmd)
    c1 = cert("suzuki", "suzuki", "jump,deploy", "-5m:+8h", 1)
    res["suzuki_cert"] = ssh(config(k / "suzuki", c1), "app", cmd)
    c2 = cert("suzuki", "suzuki", "jump,deploy", "-2h:-1h", 2)
    res["suzuki_expired"] = ssh(config(k / "suzuki", c2), "app", cmd)
    c3 = cert("tanaka", "tanaka", "jump,readonly", "-5m:+8h", 3)
    res["tanaka_wrong_principal"] = ssh(config(k / "tanaka", c3), "app", cmd)
    res["tanaka_bastion_only"] = forward(config(k / "tanaka", c3), "app:22")
    res["jump_shell"] = ssh(config(k / "suzuki", c1), "bastion")
    res["jump_forward_other"] = forward(config(k / "suzuki", c1), "app:80")
    res["rogue_with_ca"] = ssh(config(k / "suzuki", c1), "rogue", cmd)
    empty = OUT / "known_hosts_empty"
    empty.write_text("")
    res["rogue_tofu_accept_new"] = ssh(config(k / "suzuki", c1, known=empty, strict="accept-new"), "rogue", cmd)
    t = time.perf_counter()
    push_krl("serial: 1\nid: tanaka@komorebi\n")
    res["krl_push_seconds"] = round(time.perf_counter() - t, 2)
    res["suzuki_after_revoke"] = ssh(config(k / "suzuki", c1), "app", cmd)
    res["tanaka_after_revoke"] = forward(config(k / "tanaka", c3), "app:22")
    c4 = cert("suzuki", "suzuki", "jump,deploy", "-5m:+8h", 4)
    res["suzuki_new_cert"] = ssh(config(k / "suzuki", c4), "app", cmd)
    res["ishikawa_still"] = ssh(config(k / "ishikawa"), "app", cmd)
    for r in res.values():
        if isinstance(r, dict):
            r["err"] = re.sub(r"\d+\.\d+\.\d+\.\d+", "<IP>", r["err"])
    (FIX / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, text in certs.items():
        text = re.sub(r"^.*?:\n", f"{name}:\n", text, count=1)          # 1行目の、手元のフォルダの場所を消す
        (FIX / f"{name.removesuffix('.pub')}.txt").write_text(re.sub(r"SHA256:\S+", "SHA256:<指紋>", text))
    logs = sh("docker", "logs", "uitho-ssh-app").stderr + sh("docker", "logs", "uitho-ssh-bastion").stderr
    keep = [re.sub(r"\d+\.\d+\.\d+\.\d+", "<IP>", re.sub(r"SHA256:\S+", "SHA256:<指紋>", line))
            for line in logs.splitlines() if re.search(r"Accepted|revoked|expired|not allowed|refusing|Certificate invalid|denied", line, re.I)]
    (FIX / "sshd.log").write_text("\n".join(keep) + "\n")
    for k2, v in res.items():
        print(k2, v if not isinstance(v, dict) else f"{'入れた' if v['ok'] else '入れない'} {v['out'] or v['err']}")


def down():
    for name in HOSTS:
        sh("docker", "rm", "-f", f"uitho-ssh-{name}", check=False)
    sh("docker", "network", "rm", NET, check=False)
    sh("docker", "rmi", IMAGE, check=False)
    print("消した")


if __name__ == "__main__":
    {"up": up, "run": run, "down": down}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
