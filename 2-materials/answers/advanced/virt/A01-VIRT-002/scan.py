"""A01-VIRT-002-H2 の模範解答：Debian のバージョンを比べ、パッケージの一覧から脆弱性を探し、SBOM を作る。"""

import re
from urllib.parse import quote

SEVERITY = ["critical", "high", "medium", "low"]


def _order(c):
    if c == "~":
        return -1
    if c.isalpha():
        return ord(c)
    return ord(c) + 256


def _cmp_part(a, b):
    """Debian の決まり：文字の部分と数字の部分を交互に比べる。~ は何よりも小さい（空よりも）。"""
    while a or b:
        ta = re.match(r"\D*", a).group()
        tb = re.match(r"\D*", b).group()
        a, b = a[len(ta):], b[len(tb):]
        for i in range(max(len(ta), len(tb))):
            ca = _order(ta[i]) if i < len(ta) else 0
            cb = _order(tb[i]) if i < len(tb) else 0
            if ca != cb:
                return -1 if ca < cb else 1
        na = re.match(r"\d*", a).group()
        nb = re.match(r"\d*", b).group()
        a, b = a[len(na):], b[len(nb):]
        if int(na or 0) != int(nb or 0):
            return -1 if int(na or 0) < int(nb or 0) else 1
    return 0


def split(v):
    """(epoch, upstream, revision)。epoch がなければ 0、revision がなければ "0"。"""
    epoch = 0
    if ":" in v:
        e, v = v.split(":", 1)
        epoch = int(e)
    if "-" in v:
        up, rev = v.rsplit("-", 1)
    else:
        up, rev = v, "0"
    return epoch, up, rev


def compare(a, b):
    """a < b なら -1、同じなら 0、a > b なら 1。"""
    ea, ua, ra = split(a)
    eb, ub, rb = split(b)
    if ea != eb:
        return -1 if ea < eb else 1
    return _cmp_part(ua, ub) or _cmp_part(ra, rb)


def parse_status(text):
    """/var/lib/dpkg/status から、入っているパッケージを {"name", "version", "arch", "source", "source_version"} のリストに。

    Status が "install ok installed" のものだけ。Source がなければ名前と同じ。
    Source に "(版)" が付いていればそれが source_version、なければ Version。
    """
    out = []
    for block in text.strip().split("\n\n"):
        f = {}
        for line in block.splitlines():
            if line[:1] in (" ", "\t") or ":" not in line:
                continue
            k, v = line.split(":", 1)
            f[k] = v.strip()
        if f.get("Status") != "install ok installed":
            continue
        src, sver = f.get("Source", f["Package"]), f["Version"]
        m = re.match(r"(\S+)\s+\((.+)\)", src)
        if m:
            src, sver = m.group(1), m.group(2)
        out.append({"name": f["Package"], "version": f["Version"], "arch": f.get("Architecture", ""),
                    "source": src, "source_version": sver})
    return sorted(out, key=lambda p: p["name"])


def scan(packages, advisories):
    """当てはまる脆弱性のリスト。source が同じで、source_version < fixed（fixed が null なら、修正がないので当てはまる）。

    返すのは {"id", "source", "packages", "installed", "fixed", "severity"}。packages はその source の名前を並べたもの。
    並べ方：重さ（critical → low）、そのあと id。
    """
    by_src = {}
    for p in packages:
        by_src.setdefault(p["source"], []).append(p)
    out = []
    for a in advisories:
        pk = by_src.get(a["source"])
        if not pk:
            continue
        inst = pk[0]["source_version"]
        if a["fixed"] is None or compare(inst, a["fixed"]) < 0:
            out.append({"id": a["id"], "source": a["source"], "packages": sorted(p["name"] for p in pk),
                        "installed": inst, "fixed": a["fixed"], "severity": a["severity"]})
    return sorted(out, key=lambda x: (SEVERITY.index(x["severity"]), x["id"]))


def purl(p):
    return f"pkg:deb/debian/{p['name']}@{quote(p['version'], safe=':')}?arch={p['arch']}"


def sbom(packages, image_name):
    """CycloneDX の形をまねた、いちばん小さい SBOM。"""
    return {"bomFormat": "CycloneDX", "specVersion": "1.5",
            "metadata": {"component": {"type": "container", "name": image_name}},
            "components": [{"type": "library", "name": p["name"], "version": p["version"], "purl": purl(p)} for p in packages]}
