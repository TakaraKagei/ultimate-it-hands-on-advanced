"""実験室の中で（root で）動かす。本物の sudo の判定と、自分の sudoers.py の判定を比べる。

    docker run --rm -v "$PWD/02-os/05-perms:/work" uitho-perms python3 /work/tools/compare_sudo.py
"""

import json
import subprocess
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import sudoers as S  # noqa: E402

ROLES = {
    "data": ["/usr/bin/systemctl restart nightly.service", "/usr/bin/systemctl status nightly.service",
             "/usr/bin/journalctl -u nightly.service", "sudoedit /etc/uitho/nightly.conf"],
    "store": ["/usr/local/sbin/uitho-backup \"\""],
}
CHECKS = [
    ("suzuki", "/usr/bin/systemctl restart nightly.service"),
    ("suzuki", "/usr/bin/systemctl stop nightly.service"),
    ("suzuki", "/usr/bin/systemctl restart nightly.service ssh.service"),
    ("suzuki", "/usr/bin/systemctl stop nightly.service --now"),
    ("suzuki", "/usr/bin/less /var/log/syslog"),
    ("suzuki", "/usr/bin/less /var/log/../../etc/shadow"),
    ("suzuki", "/usr/bin/find /etc -name shadow"),
    ("tanaka", "/srv/scripts/backup.sh"),
    ("tanaka", "/usr/local/sbin/uitho-backup"),
    ("tanaka", "/usr/local/sbin/uitho-backup --dest /etc"),
    ("yamada", "/usr/bin/bash"),
    ("kuroda", "/usr/bin/id"),
]


def sh(*cmd, inp=None):
    return subprocess.run(cmd, capture_output=True, text=True, input=inp)


def groups(user):
    return sh("id", "-Gn", user).stdout.split()


def install(name, text):
    f = Path("/etc/sudoers.d/uitho")
    tmp = Path("/tmp/uitho.sudoers")
    tmp.write_text(text)
    chk = sh("visudo", "-cf", str(tmp))
    if chk.returncode:
        print(f"visudo が断りました：{chk.stdout}{chk.stderr}")
        return False
    tmp.chmod(0o440)
    f.write_bytes(tmp.read_bytes())
    f.chmod(0o440)
    return True


def compare(name, text):
    rules = S.parse(text)
    print(f"\n■ {name}")
    if not install(name, text):
        return []
    rows, ok = [], 0
    for user, cmd in CHECKS:
        real = sh("sudo", "-l", "-U", user, *cmd.split()).returncode == 0
        mine, nopw = S.allowed(rules, user, groups(user), cmd)
        ok += real == mine
        rows.append({"user": user, "command": cmd, "real": real, "model": mine, "nopasswd": nopw})
        print(f"  {'✅' if real == mine else '❌'} {user:<7} {cmd:<52} 本物：{'できる' if real else 'できない'}"
              + ("" if real == mine else f"　自分：{'できる' if mine else 'できない'}"))
    print(f"  {ok} / {len(CHECKS)} が一致")
    return rows


def escapes(text):
    """許された道具から、root のシェル（命令）に抜けられるか。"""
    install("山田さんの案", text)
    tries = {
        "find": ["sudo", "-n", "/usr/bin/find", "/etc", "-maxdepth", "0", "-exec", "/usr/bin/id", "-u", ";"],
        "less": ["sudo", "-n", "/usr/bin/less", "/var/log/../../etc/shadow"],
    }
    out = {}
    for k, cmd in tries.items():
        r = sh("runuser", "-u", "suzuki", "--", *cmd, inp="")
        out[k] = (r.returncode, (r.stdout.strip().splitlines() or [""])[0][:40], r.stderr.strip()[:80])
    return out


if __name__ == "__main__":
    yamada = (L / "review" / "yamada_sudoers").read_text()
    mine = S.render(ROLES)
    Path("/usr/local/sbin/uitho-backup").write_text("#!/bin/sh\necho backup\n")
    Path("/usr/local/sbin/uitho-backup").chmod(0o755)
    res = {"yamada": compare("山田さんの案", yamada), "mine": compare("自分の render() の決まり", mine)}
    esc = escapes(yamada)
    print("\n■ 山田さんの案で、データの係（suzuki）がパスワードなしで試す")
    rc, first, err = esc["find"]
    print(f"  sudo find … -exec id -u：終了コード {rc}、出力 {first or err}（0 は root）")
    w = sh("runuser", "-u", "tanaka", "--", "test", "-w", "/srv/scripts/backup.sh").returncode == 0
    print(f"  店の係（tanaka）が /srv/scripts/backup.sh を書きかえられる：{'はい' if w else 'いいえ'}"
          "（書きかえた中身が root で動く）")
    esc["backup_writable"] = w
    rc, first, err = esc["less"]
    print(f"  sudo less /var/log/../../etc/shadow：終了コード {rc}、{err or first}")
    print("    （less はパスワードを聞く設定なので -n では断られる。パスワードを入れれば、/etc/shadow も読める）")
    print("\n自分の決まり：\n" + mine)
    print("自分の audit()：山田さんの案 → " + "、".join(f"{n}行目 {c}" for n, c in S.audit(yamada)))
    print("               自分の決まり → " + ("問題なし" if not S.audit(mine) else str(S.audit(mine))))
    res["escapes"] = esc
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "sudo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
