"""練習用の「お店の管理の仕組み」（11-08）。ログイン・セッション・API トークン・メールの転送の決まり・IP の遮断だけを持つ。
実験のために、攻撃者がこの事件で手に入れたもの（盗んだパスワード・セッション・トークン・転送の決まり）を、最初から入れておく。"""

import copy

START = {
    "users": {"sato": {"password": "stolen-pass", "mfa": False, "staff": True},
              "suzuki": {"password": "s-pass", "mfa": True, "staff": True},
              "member0123": {"password": "stolen-123", "mfa": False, "staff": False},
              "member0456": {"password": "stolen-456", "mfa": False, "staff": False}},
    "sessions": {"s_9c1e": "sato", "s_41aa": "member0123", "s_77d0": "member0456", "s_0b02": "suzuki"},
    "tokens": {"tok_7f3a": {"owner": "sato", "scope": "members:read"}, "tok_1c55": {"owner": "suzuki", "scope": "orders:read"}},
    "mail_rules": {"rule_12": {"mailbox": "sato", "forward_to": "archive@evil.example"}},
    "blocked_ips": [],
}


class Service:
    def __init__(self):
        self.s = copy.deepcopy(START)

    # ---- 守る側の操作
    def change_password(self, user, revoke_sessions=False):
        self.s["users"][user]["password"] = "new-" + user
        if revoke_sessions:
            self.s["sessions"] = {k: v for k, v in self.s["sessions"].items() if v != user}

    def revoke_sessions(self, user):
        self.s["sessions"] = {k: v for k, v in self.s["sessions"].items() if v != user}

    def revoke_tokens(self, owner):
        self.s["tokens"] = {k: v for k, v in self.s["tokens"].items() if v["owner"] != owner}

    def revoke_token(self, tok):
        self.s["tokens"].pop(tok, None)

    def delete_mail_rules(self, mailbox):
        self.s["mail_rules"] = {k: v for k, v in self.s["mail_rules"].items() if v["mailbox"] != mailbox}

    def require_mfa(self, user):
        self.s["users"][user]["mfa"] = True

    def block_ip(self, ip):
        self.s["blocked_ips"].append(ip)

    # ---- 使う側（攻撃者も同じ入口を使う）
    def login(self, user, password, ip, mfa_code=None):
        if ip in self.s["blocked_ips"]:
            return "blocked_ip"
        u = self.s["users"].get(user)
        if not u or u["password"] != password:
            return "fail"
        if u["mfa"] and not mfa_code:
            return "mfa_failed"
        return "ok"

    def use_session(self, sid, ip):
        if ip in self.s["blocked_ips"]:
            return "blocked_ip"
        return "ok" if sid in self.s["sessions"] else "no_session"

    def use_token(self, tok, ip):
        if ip in self.s["blocked_ips"]:
            return "blocked_ip"
        return "ok" if tok in self.s["tokens"] else "no_token"

    def new_mail(self, mailbox):
        return [r["forward_to"] for r in self.s["mail_rules"].values() if r["mailbox"] == mailbox] or "not_forwarded"

    def legit(self):
        """ふだんの利用が続けられるか（鈴木さんのセッションとトークン）。"""
        return self.use_session("s_0b02", "192.0.2.2") == "ok" and self.use_token("tok_1c55", "192.0.2.2") == "ok"
