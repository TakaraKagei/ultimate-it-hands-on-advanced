"""実験室の中で（root で）動かす。本物の Linux の判定と、自分の perms.py の判定を比べる。

    docker run --rm -v "$PWD/02-os/05-perms:/work" uitho-perms python3 /work/tools/compare_perms.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(L))
import perms as P  # noqa: E402

GROUPS = {}


def sh(cmd, user=None, umask=None):
    if umask:
        cmd = f"umask {umask}; {cmd}"
    full = ["bash", "-c", cmd] if user is None else ["runuser", "-u", user, "--", "bash", "-c", cmd]
    return subprocess.run(full, capture_output=True, text=True)


def groups(user):
    if user not in GROUPS:
        GROUPS[user] = sh(f"id -Gn {user}").stdout.split()
    return GROUPS[user]


def node(path):
    out = sh(f"getfacl -p '{path}'").stdout
    return P.from_getfacl(out, is_dir=os.path.isdir(path))


def real(user, op, path):
    test = {"r": f"test -r '{path}'", "w": f"test -w '{path}'", "x": f"test -x '{path}'",
            "read": f"cat '{path}' >/dev/null", "ls": f"ls '{path}' >/dev/null",
            "delete": f"rm -f '{path}'",
            "write": f"python3 -c 'open(\"{path}\", \"r+\").write(\"x\")'"}[op]
    return sh(test, user).returncode == 0


def model(user, op, path):
    gs = groups(user)
    parents = [Path(*Path(path).parts[:i]) for i in range(2, len(Path(path).parts))]
    if not all(P.access(node(str(d)), user, gs, "x") for d in parents):
        return False
    if op == "delete":
        return P.can_delete(node(str(Path(path).parent)), node(path), user, gs)
    want = {"read": "r", "write": "w", "ls": "rx"}.get(op, op)
    return P.access(node(path), user, gs, want)


CASES = [
    ("1 ふつうの 770 のフォルダ",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 770 /srv/s/rep",
     [("suzuki", "touch /srv/s/rep/a.csv", "022")],
     [("yamada", "read", "/srv/s/rep/a.csv"), ("yamada", "write", "/srv/s/rep/a.csv"),
      ("tanaka", "ls", "/srv/s/rep"), ("kuroda", "read", "/srv/s/rep/a.csv")]),
    ("2 setgid でグループを引きつぐ",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 2770 /srv/s/rep",
     [("suzuki", "touch /srv/s/rep/a.csv", "002")],
     [("yamada", "write", "/srv/s/rep/a.csv"), ("yamada", "delete", "/srv/s/rep/a.csv")]),
    ("3 sticky で、ほかの人のファイルを消せない",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 3770 /srv/s/rep",
     [("suzuki", "touch /srv/s/rep/a.csv", "002")],
     [("yamada", "write", "/srv/s/rep/a.csv"), ("yamada", "delete", "/srv/s/rep/a.csv"),
      ("suzuki", "delete", "/srv/s/rep/a.csv")]),
    ("4 ACL で田中さんだけ読める（新しいファイルには付かない）",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 2770 /srv/s/rep"
     " && setfacl -m u:tanaka:r-x /srv/s/rep",
     [("suzuki", "touch /srv/s/rep/a.csv", "007")],
     [("tanaka", "ls", "/srv/s/rep"), ("tanaka", "read", "/srv/s/rep/a.csv"), ("kuroda", "ls", "/srv/s/rep")]),
    ("5 既定の ACL で、新しいファイルにも付ける",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 2770 /srv/s/rep"
     " && setfacl -m u:tanaka:r-x -m d:u:tanaka:r-x -m d:g:data:rwx /srv/s/rep",
     [("suzuki", "touch /srv/s/rep/a.csv", "077")],
     [("tanaka", "read", "/srv/s/rep/a.csv"), ("tanaka", "write", "/srv/s/rep/a.csv"),
      ("yamada", "write", "/srv/s/rep/a.csv")]),
    ("6 mask が名前付きの許可を削る",
     "rm -rf /srv/s && mkdir -p /srv/s/rep && chown root:data /srv/s/rep && chmod 2770 /srv/s/rep"
     " && touch /srv/s/rep/a.csv && chgrp data /srv/s/rep/a.csv && setfacl -m u:tanaka:rw- /srv/s/rep/a.csv"
     " && setfacl -m u:tanaka:r-x /srv/s/rep && setfacl -m m::r-- /srv/s/rep/a.csv",
     [],
     [("tanaka", "read", "/srv/s/rep/a.csv"), ("tanaka", "write", "/srv/s/rep/a.csv")]),
    ("7 グループに当たると other には戻らない",
     "rm -rf /srv/s && mkdir -p /srv/s && chmod 755 /srv/s && touch /srv/s/menu.txt && chgrp store /srv/s/menu.txt"
     " && chmod 604 /srv/s/menu.txt",
     [],
     [("tanaka", "read", "/srv/s/menu.txt"), ("kuroda", "read", "/srv/s/menu.txt")]),
]


if __name__ == "__main__":
    rows, ok, n = [], 0, 0
    for title, setup, creates, checks in CASES:
        sh(setup)
        print(f"\n■ {title}")
        for user, cmd, um in creates:
            path = cmd.split()[-1]
            parent = node(str(Path(path).parent))
            primary = sh(f"id -gn {user}").stdout.strip()
            want = P.create(parent, user, primary, int(um, 8))
            sh(cmd, user, um)
            got = node(path)
            same = (want.group, want.user_obj, want.group_obj, want.other, want.named_users, want.mask) == \
                   (got.group, got.user_obj, got.group_obj, got.other, got.named_users, got.mask)
            n += 1
            ok += same
            print(f"  {'✅' if same else '❌'} {user} が umask {um} で作る → グループ {got.group}、"
                  f"{P.fmt_perm(got.user_obj)}{P.fmt_perm(got.group_obj)}{P.fmt_perm(got.other)}"
                  + (f"、ACL {got.named_users} mask {P.fmt_perm(got.mask)}" if got.mask is not None else "")
                  + ("" if same else f"（自分の予想：グループ {want.group}、{P.fmt_perm(want.user_obj)}"
                     f"{P.fmt_perm(want.group_obj)}{P.fmt_perm(want.other)}）"))
        for user, op, path in checks:
            m = model(user, op, path)
            r = real(user, op, path)
            n += 1
            ok += m == r
            rows.append({"case": title, "user": user, "op": op, "path": path, "real": r, "model": m})
            print(f"  {'✅' if m == r else '❌'} {user:<7} {op:<6} {path:<22} 本物：{'できる' if r else 'できない'}"
                  + ("" if m == r else f"　自分：{'できる' if m else 'できない'}"))
    print(f"\n{ok} / {n} が一致しました")
    # おまけ：本物の Linux には、モードと ACL のほかの守りもある
    sh("rm -rf /srv/s && mkdir -p /srv/s && chown root:data /srv/s && chmod 3770 /srv/s")
    sh("touch /srv/s/a.csv", "suzuki", "002")
    pr = sh("cat /proc/sys/fs/protected_regular").stdout.strip()
    app = sh("echo x >> /srv/s/a.csv", "yamada").returncode == 0
    print(f"\n■ おまけ：fs.protected_regular = {pr}")
    print(f"  yamada が sticky のフォルダで、鈴木さんのファイルに >> で書き足す：{'できる' if app else 'できない'}"
          "（>> はファイルを作るかもしれない開き方。モードでは書けるのに断られる）")
    rows.append({"case": "protected_regular", "value": pr, "append_allowed": app})
    (L / "out").mkdir(exist_ok=True)
    (L / "out" / "perms.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
