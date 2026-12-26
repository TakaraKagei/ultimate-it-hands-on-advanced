"""A01-SEC-008-H2 の模範解答：被害の範囲（残された入口・持ち出されたもの）を調べ、封じ込めの手順を作り、証拠を確かめる。"""

import hashlib
import json
from pathlib import Path

PERSIST = {"api_token_created": "api_token", "mail_rule_created": "mail_rule"}


def persistence(events, accounts):
    """accounts が作った、あとから使える入口を [{"kind", "id", "by", "time"}]（時刻の順）。
    api_token_created → "api_token"、mail_rule_created → "mail_rule"。"""
    return [{"kind": PERSIST[e["what"]], "id": e["target"], "by": e["user"], "time": e["time"]}
            for e in sorted(events, key=lambda e: e["time"])
            if e["source"] == "audit" and e["what"] in PERSIST and e["user"] in accounts]


def exposure(events, accounts, bad_ips, persist):
    """{"exports": 持ち出しの回数, "export_rows": 持ち出された行の合計, "member_pages": 乗っ取られた人が攻撃の IP から見た /admin/members の数,
        "forwarded_mails": 転送されたメールの数, "after_reset": パスワードの変更より後の、攻撃者の記録の数}。
    攻撃者の操作：persist の id（トークン）か、accounts の人が bad_ips から行った access と audit。"""
    ids = {p["id"] for p in persist}
    exports = [e for e in events if e["source"] == "audit" and e["what"] == "members_exported" and e["user"] in ids]
    pages = [e for e in events if e["source"] == "access" and e["user"] in accounts and e["ip"] in bad_ips
             and e["path"].startswith("/admin/members")]
    fwd = [e for e in events if e["source"] == "audit" and e["what"] == "mail_forwarded" and e["target"] in ids]
    resets = [e["time"] for e in events if e["source"] == "audit" and e["what"] == "password_reset"]
    def attacker(e):
        return e["source"] in ("access", "audit") and (e["user"] in ids or (e["user"] in accounts and e["ip"] in bad_ips))
    after = [e for e in events if resets and e["time"] > min(resets) and attacker(e)]
    return {"exports": len(exports), "export_rows": sum(e["detail"]["rows"] for e in exports), "member_pages": len(pages),
            "forwarded_mails": len(fwd), "after_reset": len(after)}


def plan(accounts, persist, bad_ips, no_mfa_staff):
    """封じ込めの手順を [(操作, 相手)] で。
    人ごと（名前の順）に ("revoke_sessions", 人)・("change_password", 人)。次に persist の順に ("revoke_token", id) か ("delete_mail_rules", 人)
    （転送の決まりは、作った人のメールボックスごと消す）。次に no_mfa_staff のうち accounts にいる人に ("require_mfa", 人)（名前の順）。
    最後に ("block_ip", IP)（IP の順）。"""
    steps = []
    for u in sorted(accounts):
        steps += [("revoke_sessions", u), ("change_password", u)]
    for p in persist:
        steps.append(("revoke_token", p["id"]) if p["kind"] == "api_token" else ("delete_mail_rules", p["by"]))
    steps += [("require_mfa", u) for u in sorted(set(no_mfa_staff) & set(accounts))]
    steps += [("block_ip", ip) for ip in sorted(bad_ips)]
    return steps


def apply(service, steps):
    """手順を、練習用の Service に実行する（操作の名前は Service のメソッドの名前と同じ）。"""
    for op, x in steps:
        getattr(service, op)(x)


def verify_manifest(manifest_path, folder):
    """{ファイル名: SHA-256 が一覧と同じか}（一覧の順）。ファイルがなければ False。"""
    m = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    out = {}
    for r in m["files"]:
        p = Path(folder) / r["file"]
        out[r["file"]] = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == r["sha256"]
    return out
