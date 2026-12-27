"""A01-OS-005-H1 のチェック内容。getfacl の出力と、期待する判定は、Debian trixie のコンテナで本物を確かめたもの。"""

from helpers import load

DIR = """# file: /srv/s/rep
# owner: root
# group: data
# flags: -s-
user::rwx
user:tanaka:r-x
group::rwx
mask::rwx
other::---
default:user::rwx
default:user:tanaka:r-x
default:group::rwx
default:group:data:rwx
default:mask::rwx
default:other::---
"""
FILE = """# file: /srv/s/rep/a.csv
# owner: suzuki
# group: data
user::rw-
user:tanaka:r-x\t#effective:r--
group::rwx\t#effective:rw-
group:data:rwx\t#effective:rw-
mask::rw-
other::---
"""
DATA = ["suzuki", "data"]


def test_1_getfaclを読む():
    p = load("perms")
    assert p.parse_perm("r-x") == 5 and p.fmt_perm(6) == "rw-"
    d = p.from_getfacl(DIR, is_dir=True)
    assert (d.owner, d.group, d.setgid, d.sticky) == ("root", "data", True, False)
    assert d.named_users == {"tanaka": 5} and d.mask == 7 and d.other == 0
    assert d.default["named_groups"] == {"data": 7} and d.default["mask"] == 7
    f = p.from_getfacl(FILE)
    assert f.group_obj == 7 and f.mask == 6 and f.named_users == {"tanaka": 5} and f.default is None


def test_2_判定の順番():
    p = load("perms")
    f = p.from_getfacl(FILE)
    assert p.access(f, "tanaka", ["tanaka", "store"], "r") is True
    assert p.access(f, "tanaka", ["tanaka", "store"], "w") is False, "mask が r-- に削る"
    assert p.access(f, "yamada", ["yamada", "data"], "w") is True
    assert p.access(f, "kuroda", ["kuroda"], "r") is False
    menu = p.Node("root", "store", 6, 0, 4)
    assert p.access(menu, "tanaka", ["tanaka", "store"], "r") is False, "グループに当たったら other に戻らない"
    assert p.access(menu, "kuroda", ["kuroda"], "r") is True


def test_3_消せるか():
    p = load("perms")
    d = p.Node("root", "data", 7, 7, 0, setgid=True, is_dir=True)
    f = p.Node("suzuki", "data", 6, 6, 4)
    assert p.can_delete(d, f, "yamada", ["yamada", "data"]) is True
    d.sticky = True
    assert p.can_delete(d, f, "yamada", ["yamada", "data"]) is False
    assert p.can_delete(d, f, "suzuki", DATA) is True
    assert p.can_delete(d, f, "tanaka", ["tanaka", "store"]) is False


def test_4_新しく作ったもの():
    p = load("perms")
    plain = p.Node("root", "data", 7, 7, 0, is_dir=True)
    n = p.create(plain, "suzuki", "suzuki", 0o022)
    assert (n.group, n.user_obj, n.group_obj, n.other) == ("suzuki", 6, 4, 4)
    plain.setgid = True
    n = p.create(plain, "suzuki", "suzuki", 0o002)
    assert (n.group, n.group_obj, n.setgid) == ("data", 6, False)
    sub = p.create(plain, "suzuki", "suzuki", 0o002, is_dir=True)
    assert sub.setgid is True and sub.group == "data"
    d = p.from_getfacl(DIR, is_dir=True)
    n = p.create(d, "suzuki", "suzuki", 0o077)
    assert (n.group, n.user_obj, n.group_obj, n.other, n.mask) == ("data", 6, 7, 0, 6), "既定の ACL があると umask は使わない"
    assert n.named_users == {"tanaka": 5}
    assert p.access(n, "tanaka", ["tanaka", "store"], "r") and not p.access(n, "tanaka", ["tanaka", "store"], "w")
