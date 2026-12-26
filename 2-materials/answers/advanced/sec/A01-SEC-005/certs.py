"""A01-SEC-005-H1 の模範解答：SSH の証明書を読み、sshd と同じ順で「入れるか」を判定する。記録から、だれが入ったかを数える。"""

import re
from collections import Counter
from datetime import datetime


def parse_cert(text):
    """ssh-keygen -L の出力を辞書に。valid_from・valid_to は datetime（forever なら None）。"""
    lines = text.splitlines()
    out = {"type": None, "key_id": None, "serial": None, "valid_from": None, "valid_to": None,
           "principals": [], "critical": {}, "extensions": []}
    section = None
    for line in lines:
        s = line.strip()
        if s.startswith("Type:"):
            out["type"] = "host" if "host certificate" in s else "user"
        elif s.startswith("Key ID:"):
            out["key_id"] = s.split(":", 1)[1].strip().strip('"')
        elif s.startswith("Serial:"):
            out["serial"] = int(s.split(":", 1)[1])
        elif s.startswith("Valid:"):
            m = re.match(r"Valid: from (\S+) to (\S+)", s)
            if m:
                out["valid_from"], out["valid_to"] = (datetime.fromisoformat(x) for x in m.groups())
        elif s.startswith(("Principals:", "Critical Options:", "Extensions:")):
            section = s.split(":")[0]
            if "(none)" in s:
                section = None
        elif section and line.startswith("                "):
            if section == "Principals":
                out["principals"].append(s)
            elif section == "Critical Options":
                k, _, v = s.partition(" ")
                out["critical"][k] = v.strip()
            else:
                out["extensions"].append(s)
        else:
            section = None if not line.startswith("                ") else section
    return out


def decide(cert, user, now, allowed, revoked_serials=(), revoked_ids=()):
    """(入れるか, 理由)。理由は "revoked"・"not_yet_valid"・"expired"・"no_principal"・"ok" の順で最初に当たるもの。
    allowed は、そのアカウントの principals ファイルに書いた名前の集まり。"""
    if cert["serial"] in revoked_serials or cert["key_id"] in revoked_ids:
        return False, "revoked"
    if cert["valid_from"] and now < cert["valid_from"]:
        return False, "not_yet_valid"
    if cert["valid_to"] and now >= cert["valid_to"]:
        return False, "expired"
    if not set(cert["principals"]) & set(allowed):
        return False, "no_principal"
    return True, "ok"


def parse_log(lines):
    """sshd の記録から [{"result", "user", "method", "key_id", "serial", "reason"}]。
    Accepted publickey（証明書なら ID と serial、ただの鍵なら key_id は None）・Refusing certificate・revoked by file。"""
    out = []
    for line in lines:
        m = re.search(r"Accepted publickey for (\S+) .*? ID (\S+) \(serial (\d+)\)", line)
        if m:
            out.append({"result": "accepted", "user": m[1], "method": "cert", "key_id": m[2], "serial": int(m[3]), "reason": None})
            continue
        m = re.search(r"Accepted publickey for (\S+) ", line)
        if m:
            out.append({"result": "accepted", "user": m[1], "method": "key", "key_id": None, "serial": None, "reason": None})
            continue
        m = re.search(r'Refusing certificate ID "([^"]+)" serial=(\d+) .*?CA SHA256:\S+ (.+)$', line)
        if m:
            out.append({"result": "refused", "user": None, "method": "cert", "key_id": m[1], "serial": int(m[2]), "reason": m[3]})
            continue
        if "revoked by file" in line:
            out.append({"result": "revoked", "user": None, "method": "cert" if "CERT" in line else "key", "key_id": None,
                        "serial": None, "reason": "revoked"})
    return out


def who(events):
    """入れた記録を「だれか」で数える。証明書なら key_id、ただの鍵なら "（だれか分からない）"。Counter で。"""
    return Counter(e["key_id"] or "（だれか分からない）" for e in events if e["result"] == "accepted")
