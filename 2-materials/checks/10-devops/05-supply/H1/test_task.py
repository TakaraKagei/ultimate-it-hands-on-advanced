"""A01-DEVOPS-005-H1 のチェック内容。fixtures/packages.json は、教材の仮想環境に入っていた部品の本物の記録。"""

import json

from helpers import TARGET, load

PK = json.loads((TARGET / "fixtures" / "packages.json").read_text())
POL = json.loads((TARGET / "fixtures" / "license_policy.json").read_text())


def pkg(name):
    return next(p for p in PK if p["name"] == name)


def test_1_名前とライセンス():
    s = load("sbom")
    assert s.purl("typing_extensions", "4.16.0") == "pkg:pypi/typing-extensions@4.16.0"
    assert s.purl("Zope.Interface__x", "1") == "pkg:pypi/zope-interface-x@1"
    assert s.license_of(pkg("numpy"), POL) == "BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0"
    assert s.license_of(pkg("PyYAML"), POL) == "MIT", "License が知っている ID なら使う"
    assert s.license_of(pkg("matplotlib"), POL) == "PSF-2.0", "License の欄が長い文なら、分類を使う"
    assert s.license_of(pkg("Jinja2"), POL) == "LicenseRef-BSD-unspecified"
    assert s.license_of({"name": "x", "classifiers": []}, POL) == "UNKNOWN"


def test_2_SBOM():
    s = load("sbom")
    b = s.sbom(PK, POL)
    assert b["bomFormat"] == "CycloneDX" and len(b["components"]) == 31
    c = next(c for c in b["components"] if c["name"] == "packaging")
    assert c["bom-ref"] == c["purl"] == "pkg:pypi/packaging@26.4" and c["licenses"] == [{"expression": "Apache-2.0 OR BSD-2-Clause"}]
    assert next(c for c in b["components"] if c["name"] == "click")["licenses"] == [{"license": {"id": "BSD-3-Clause"}}]
    assert len(b["dependencies"]) == 9
    mpl = next(d for d in b["dependencies"] if d["ref"].startswith("pkg:pypi/matplotlib@"))
    assert "pkg:pypi/pyparsing@3.3.4" in mpl["dependsOn"]


def test_3_判定と使っている部品():
    s = load("sbom")
    assert s.verdict("Apache-2.0 OR BSD-2-Clause", POL) == "allow"
    assert s.verdict("MIT AND GPL-3.0-only", POL) == "deny"
    assert s.verdict("MIT AND MIT-CMU", POL) == "review"
    assert s.verdict("GPL-3.0-only OR MIT", POL) == "allow"
    bad = sorted(p["name"] for p in PK if s.verdict(s.license_of(p, POL), POL) != "allow")
    assert bad == ["Jinja2", "cycler", "kiwisolver", "pillow"]
    b = s.sbom(PK, POL)
    assert s.who_pulls(b, "MarkupSafe") == ["jinja2", "zensical"], "直接と間接の両方"
