"""A01-SEC-008-H2 のチェック内容。"""

import importlib.util
import shutil
import tempfile
from pathlib import Path

from helpers import TARGET, load

LOGS = TARGET / "logs"


def events():
    t = load("timeline")
    r = lambda n: (LOGS / n).read_text(encoding="utf-8").splitlines()
    au = t.parse_auth(r("auth.jsonl"))
    ev = t.merge(au, t.parse_access(r("access.log")), t.parse_audit(r("admin_audit.jsonl")))
    bad = sorted(t.stuffing_ips(au))
    return ev, bad, t.compromised(au, bad)


def test_1_残された入口():
    s = load("scope")
    ev, bad, comp = events()
    p = s.persistence(ev, comp)
    assert [(x["kind"], x["id"], x["by"]) for x in p] == [("api_token", "tok_7f3a", "sato"), ("mail_rule", "rule_12", "sato")]
    assert s.persistence(ev, ["suzuki"]) == []


def test_2_被害の範囲():
    s = load("scope")
    ev, bad, comp = events()
    p = s.persistence(ev, comp)
    assert s.exposure(ev, comp, bad, p) == {"exports": 2, "export_rows": 6001, "member_pages": 31, "forwarded_mails": 3, "after_reset": 3}


def test_3_封じ込めの手順で全部閉じる():
    s = load("scope")
    ev, bad, comp = events()
    steps = s.plan(comp, s.persistence(ev, comp), bad, ["sato", "kimura"])
    assert steps[:2] == [("revoke_sessions", "member0123"), ("change_password", "member0123")]
    assert ("revoke_token", "tok_7f3a") in steps and ("delete_mail_rules", "sato") in steps
    assert [x for x in steps if x[0] == "require_mfa"] == [("require_mfa", "sato")]
    assert steps[-5:] == [("block_ip", ip) for ip in bad]
    service = load("app.service")
    spec = importlib.util.spec_from_file_location("ir_lab_for_test", TARGET / "tools" / "ir_lab.py")
    ir = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ir)
    sv = service.Service()
    s.apply(sv, steps)
    left = [a for a, f in ir.ATTACKS if f(sv) == "ok" or isinstance(f(sv), list)]
    assert left == [], f"まだ開いている：{left}"
    assert sv.legit(), "ふだんの利用（鈴木さん）は止めない"


def test_4_証拠を確かめる():
    with tempfile.TemporaryDirectory() as d:
        check_evidence(Path(d))


def check_evidence(tmp_path):
    s = load("scope")
    for p in LOGS.iterdir():
        shutil.copy(p, tmp_path / p.name)
    m = TARGET / "fixtures" / "manifest.json"
    assert s.verify_manifest(m, tmp_path) == {"access.log": True, "admin_audit.jsonl": True, "auth.jsonl": True}
    with open(tmp_path / "access.log", "a", encoding="utf-8") as f:
        f.write("\n")
    (tmp_path / "auth.jsonl").unlink()
    assert s.verify_manifest(m, tmp_path) == {"access.log": False, "admin_audit.jsonl": True, "auth.jsonl": False}, \
        "改行を1つ足しただけでも、違うと分かる"
