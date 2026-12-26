"""A01-VIRT-002-H2 のチェック内容。fixtures/dpkg_compare.json は、本物の dpkg --compare-versions で比べた結果。
dpkg_status_slim.txt は python:3.14-slim の中のパッケージの一覧。advisories.json は練習用の架空の脆弱性情報。"""

import json

from helpers import TARGET, load


def fx(name):
    return (TARGET / "fixtures" / name).read_text(encoding="utf-8")


def test_1_バージョンを比べる():
    s = load("scan")
    m = {-1: "lt", 0: "eq", 1: "gt"}
    for c in json.loads(fx("dpkg_compare.json")):
        assert m[s.compare(c["a"], c["b"])] == c["dpkg"], f"{c['a']} と {c['b']}：dpkg は {c['dpkg']}"
        assert s.compare(c["b"], c["a"]) == -s.compare(c["a"], c["b"])


def test_2_分ける():
    s = load("scan")
    assert s.split("1:2.3-4") == (1, "2.3", "4")
    assert s.split("2.3") == (0, "2.3", "0")
    assert s.split("1.0-2-3") == (0, "1.0-2", "3"), "revision は最後の - の後ろ"


def test_3_一覧を読む():
    s = load("scan")
    pk = s.parse_status(fx("dpkg_status_slim.txt"))
    assert len(pk) == 87
    by = {p["name"]: p for p in pk}
    assert by["bash"]["source"] == "bash" and by["bash"]["source_version"] == "5.2.37-2" and by["bash"]["version"] == "5.2.37-2+b10"
    assert by["libssl3t64"]["source"] == "openssl" and by["libssl3t64"]["source_version"] == "3.5.10-1~deb13u1"
    assert by["openssl"]["source"] == "openssl"
    assert [p["name"] for p in pk] == sorted(by)
    extra = "Package: gone\nStatus: deinstall ok config-files\nVersion: 1.0\n\nPackage: x\nStatus: install ok installed\nVersion: 2\n" \
            "Description: one\n more lines: here\n"
    assert [p["name"] for p in s.parse_status(extra)] == ["x"], "消したパッケージと、続きの行は読まない"


def test_4_スキャン():
    s = load("scan")
    pk = s.parse_status(fx("dpkg_status_slim.txt"))
    adv = json.loads(fx("advisories.json"))["advisories"]
    r = s.scan(pk, adv)
    assert [x["id"] for x in r] == ["UITHO-2026-0003", "UITHO-2026-0001", "UITHO-2026-0006", "UITHO-2026-0005"]
    o = r[1]
    assert o["packages"] == ["libssl3t64", "openssl", "openssl-provider-legacy"], "同じ source のパッケージをまとめる"
    assert o["installed"] == "3.5.10-1~deb13u1" and o["fixed"] == "3.5.10-1~deb13u2"
    assert r[2]["fixed"] is None, "修正がまだないものも出す"


def test_5_SBOM():
    s = load("scan")
    pk = s.parse_status(fx("dpkg_status_slim.txt"))
    b = s.sbom(pk, "uitho-img-slim")
    assert b["bomFormat"] == "CycloneDX" and b["metadata"]["component"]["name"] == "uitho-img-slim"
    assert len(b["components"]) == 87
    z = [c for c in b["components"] if c["name"] == "zlib1g"][0]
    assert z["purl"].startswith("pkg:deb/debian/zlib1g@1:1.3.dfsg%2Breally1.3.1-1%2Bdeb13u1?arch=")
