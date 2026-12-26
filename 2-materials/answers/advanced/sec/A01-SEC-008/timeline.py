"""A01-SEC-008-H1 の模範解答：3 種類の記録を、UTC にそろえて 1 本の時系列にし、攻撃の IP と乗っ取られた人を見つける。"""

import json
import re
from collections import defaultdict
from datetime import datetime, timezone

CLF = re.compile(r'(\S+) - (\S+) \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d{3}) (\d+)')


def _utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def parse_auth(lines):
    out = []
    for line in lines:
        if line.strip():
            e = json.loads(line)
            out.append({"time": _utc(e["time"]), "source": "auth", "user": e["user"], "ip": e["ip"], "what": e["result"]})
    return out


def parse_access(lines):
    """時刻の +0900 を読んで、UTC の datetime にする。"""
    out = []
    for line in lines:
        m = CLF.match(line)
        if not m:
            continue
        ip, user, ts, method, path, status, size = m.groups()
        t = datetime.strptime(ts, "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
        out.append({"time": t, "source": "access", "user": user, "ip": ip, "what": f"{method} {path} {status}",
                    "method": method, "path": path, "status": int(status), "bytes": int(size)})
    return out


def parse_audit(lines):
    out = []
    for line in lines:
        if line.strip():
            e = json.loads(line)
            out.append({"time": _utc(e["time"]), "source": "audit", "user": e["actor"], "ip": e["ip"], "what": e["action"],
                        "target": e["target"], "detail": e["detail"]})
    return out


def merge(*lists):
    """時刻の順（同じ時刻なら auth → access → audit の順）に並べた 1 本のリスト。"""
    rank = {"auth": 0, "access": 1, "audit": 2}
    return sorted((e for lst in lists for e in lst), key=lambda e: (e["time"], rank[e["source"]]))


def stuffing_ips(auth, min_users=20):
    """失敗（fail・unknown_user・mfa_failed）した人の名前が min_users 種類以上ある IP を
    {IP: {"attempts": 試した回数, "users": 失敗した名前の数, "success": [ok になった人（名前の順）]}}（IP の順）。"""
    tried, fails, ok = defaultdict(int), defaultdict(set), defaultdict(set)
    for e in auth:
        tried[e["ip"]] += 1
        if e["what"] in ("fail", "unknown_user", "mfa_failed"):
            fails[e["ip"]].add(e["user"])
        elif e["what"] in ("ok", "mfa_ok"):
            ok[e["ip"]].add(e["user"])
    return {ip: {"attempts": tried[ip], "users": len(fails[ip]), "success": sorted(ok[ip])}
            for ip in sorted(tried) if len(fails[ip]) >= min_users}


def compromised(auth, bad_ips):
    """bad_ips から ok・mfa_ok になった人を、名前の順に。"""
    return sorted({e["user"] for e in auth if e["ip"] in bad_ips and e["what"] in ("ok", "mfa_ok")})
