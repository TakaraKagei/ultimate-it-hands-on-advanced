"""A01-OS-005-H1 模範解答：Linux の権限（モード・setgid・sticky・POSIX ACL）の判定を、自分で作る。"""

from dataclasses import dataclass, field

BITS = {"r": 4, "w": 2, "x": 1}


def parse_perm(text):
    """'r-x' → 5"""
    return sum(BITS[c] for c in text if c in BITS)


def fmt_perm(n):
    """5 → 'r-x'"""
    if n is None:
        return "---"
    return "".join(c if n & BITS[c] else "-" for c in "rwx")


@dataclass
class Node:
    owner: str
    group: str
    user_obj: int                    # user::（持ち主）
    group_obj: int                   # group::（持ち主のグループ）
    other: int                       # other::
    named_users: dict = field(default_factory=dict)    # user:名前:
    named_groups: dict = field(default_factory=dict)   # group:名前:
    mask: int | None = None          # mask::（ACL が無ければ None）
    setgid: bool = False
    sticky: bool = False
    is_dir: bool = False
    default: dict | None = None      # 既定の ACL（{'user_obj': 7, 'named_users': {...}, ...}）


def _entries(lines):
    d = {"user_obj": None, "group_obj": None, "other": None, "named_users": {}, "named_groups": {}, "mask": None}
    for tag, name, perm in lines:
        p = parse_perm(perm)
        if tag == "user":
            if name:
                d["named_users"][name] = p
            else:
                d["user_obj"] = p
        elif tag == "group":
            if name:
                d["named_groups"][name] = p
            else:
                d["group_obj"] = p
        elif tag == "mask":
            d["mask"] = p
        elif tag == "other":
            d["other"] = p
    return d


def from_getfacl(text, is_dir=False):
    """getfacl -p の出力から Node を作る。"""
    owner = group = None
    flags = "---"
    access, default = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("# owner:"):
            owner = line.split(":", 1)[1].strip()
        elif line.startswith("# group:"):
            group = line.split(":", 1)[1].strip()
        elif line.startswith("# flags:"):
            flags = line.split(":", 1)[1].strip()
        elif line and not line.startswith("#"):
            entry = line.split("#")[0].strip()
            target = access
            if entry.startswith("default:"):
                entry, target = entry[len("default:"):], default
            tag, name, perm = entry.split(":")
            target.append((tag, name, perm))
    a = _entries(access)
    return Node(owner, group, a["user_obj"], a["group_obj"], a["other"], a["named_users"], a["named_groups"],
                a["mask"], setgid=flags[1] == "s", sticky=flags[2] == "t", is_dir=is_dir,
                default=_entries(default) if default else None)


def _has(perm, want):
    need = parse_perm(want)
    return perm & need == need


def access(node, user, groups, want):
    """user（所属 groups）が node に want（'r'・'w'・'x'・'rx' など）をできるか。POSIX ACL の順で調べる。"""
    if user == "root":
        return "x" not in want or node.is_dir or bool((node.user_obj | node.group_obj | node.other) & 1)
    mask = 7 if node.mask is None else node.mask
    if user == node.owner:
        return _has(node.user_obj, want)
    if user in node.named_users:
        return _has(node.named_users[user] & mask, want)
    matched = []
    if node.group in groups:
        matched.append(node.group_obj & mask)
    matched += [p & mask for g, p in node.named_groups.items() if g in groups]
    if matched:
        return any(_has(p, want) for p in matched)
    return _has(node.other, want)


def can_delete(dir_node, node, user, groups):
    """フォルダの中のファイルを消せるか。フォルダに w と x が要る。sticky なら持ち主（かフォルダの持ち主）だけ。"""
    if not access(dir_node, user, groups, "wx"):
        return False
    if dir_node.sticky and user not in (node.owner, dir_node.owner, "root"):
        return False
    return True


def create(dir_node, user, primary_group, umask, is_dir=False):
    """user が dir_node の中に新しく作ったとき、どんな Node になるか。"""
    req = 0o777 if is_dir else 0o666
    group = dir_node.group if dir_node.setgid else primary_group
    setgid = is_dir and dir_node.setgid
    d = dir_node.default
    if d is None:
        mode = req & ~umask
        return Node(user, group, mode >> 6 & 7, mode >> 3 & 7, mode & 7, setgid=setgid, is_dir=is_dir)
    # 既定の ACL があると umask は使わず、作るときのモードと既定の ACL を重ねる
    n = Node(user, group, d["user_obj"] & (req >> 6 & 7), d["group_obj"], d["other"] & (req & 7),
             dict(d["named_users"]), dict(d["named_groups"]), d["mask"], setgid=setgid, is_dir=is_dir,
             default=dict(d) if is_dir else None)
    if n.mask is not None:
        n.mask &= req >> 3 & 7
    else:
        n.group_obj &= req >> 3 & 7
    return n
