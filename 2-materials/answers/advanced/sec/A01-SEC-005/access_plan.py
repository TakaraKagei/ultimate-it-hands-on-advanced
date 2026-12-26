"""A01-SEC-005-H2 の模範解答：名簿から証明書の発行の引数を作る。辞めた人の失効の一覧と、残っている鍵を見つける。"""

from datetime import datetime, timedelta

import yaml

PROD_OPTS = ["clear", "permit-pty", "permit-port-forwarding"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def principals_for(person, roster):
    """チームの principals を名前の順に。辞めた人・名簿にない人は []。"""
    p = roster["people"].get(person)
    if not p or p["status"] != "active":
        return []
    return sorted(roster["teams"].get(p["team"], []))


def sign_args(person, env, roster, now, serial, ca="user_ca"):
    """ssh-keygen に渡す引数のリスト（公開鍵のファイルは含めない）。
    ["-s", ca, "-I", "<person>@komorebi", "-n", "a,b", "-V", "<now-5分>:<now+上限>", "-z", serial, "-O", ...]。
    時刻は YYYYMMDDHHMMSS。prod は -O で clear・permit-pty・permit-port-forwarding。
    辞めた人・principals がない人・知らない環境は ValueError。"""
    if env not in roster["environments"]:
        raise ValueError(f"知らない環境：{env}")
    names = principals_for(person, roster)
    if not names:
        raise ValueError(f"発行できない：{person}")
    fmt = "%Y%m%d%H%M%S"
    start, end = now - timedelta(minutes=5), now + timedelta(hours=roster["environments"][env])
    args = ["-s", ca, "-I", f"{person}@komorebi", "-n", ",".join(names), "-V", f"{start:{fmt}}:{end:{fmt}}", "-z", str(serial)]
    if env == "prod":
        for o in PROD_OPTS:
            args += ["-O", o]
    return args


def krl_spec(issued, roster, now):
    """KRL に書く行。辞めた人（名簿で active でない・名簿にない）の証明書のうち、now でまだ期限が来ていないものを
    "serial: N" で、serial の順に。最後は改行で終わる文字列（なければ ""）。"""
    lines = []
    for c in sorted(issued, key=lambda c: c["serial"]):
        person = c["key_id"].split("@")[0]
        if principals_for(person, roster) == [] and datetime.fromisoformat(c["valid_to"]) > now:
            lines.append(f"serial: {c['serial']}")
    return "".join(x + "\n" for x in lines)


def stale_keys(files, roster):
    """{サーバー: authorized_keys の中身} から、持ち主（コメントの @ の前）が active でない鍵を [(サーバー, コメント)] で。
    サーバーの名前の順、同じサーバーの中は書いてある順。"""
    out = []
    for host in sorted(files):
        for line in files[host].splitlines():
            parts = line.split()
            if len(parts) >= 3 and not principals_for(parts[2].split("@")[0], roster):
                out.append((host, parts[2]))
    return out
