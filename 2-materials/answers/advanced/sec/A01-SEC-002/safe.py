"""A01-SEC-002-H1 の模範解答：SQL を安全に組み立て、取りに行ってよい URL かを判定する（SSRF を防ぐ）。"""

import ipaddress
import socket
from urllib.parse import urlsplit

SORTS = {"name": "name", "price": "price"}


def search_sql(word, sort="name"):
    """(sql, params)。値は ? で渡す。LIKE の \\・%・_ は、\\ でただの文字にする。
    並べる列は SQL の値として渡せないので、決めた列だけを使う（それ以外は ValueError）。"""
    if sort not in SORTS:
        raise ValueError(f"並べられない列：{sort}")
    w = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"SELECT name, price FROM menu WHERE name LIKE ? ESCAPE '\\' ORDER BY {SORTS[sort]}", (f"%{w}%",)


def host_of(url):
    """(scheme, host, userinfo があるか)。host は小文字、IPv6 の [] は外す。読めなければ ValueError。"""
    p = urlsplit(url)
    if not p.scheme or not p.hostname:
        raise ValueError("ホストがない")
    return p.scheme.lower(), p.hostname.lower(), "@" in p.netloc


def ip_of(host):
    """IP アドレスとして読めれば ipaddress のオブジェクト、読めなければ None。
    IPv4 は、取りに行く側（getaddrinfo）と同じく、昔からの書き方（127.1・2130706433・0x7f.1・0177.0.0.1）も読む。"""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except OSError:
        return None


def is_public(ip):
    """インターネットのアドレスなら True。ループバック・私用・リンクローカル・予約・マルチキャスト・未指定は False。
    IPv4 を写した IPv6（::ffff:127.0.0.1）は、中の IPv4 で判定する。"""
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def is_safe_url(url, allowed_hosts=None, resolve=None):
    """(よいか, 理由)。
    - scheme は http か https だけ（最初に確かめる）。ホストが読めなければ "host"。userinfo（@ の前）があれば拒否
    - allowed_hosts があれば、その中のホストだけ（名前で比べる）
    - なければ、ホストの IP（名前なら resolve(host) が返す IP のリスト。resolve がなければ拒否）が、全部 is_public
    理由は "ok"・"scheme"・"userinfo"・"host"・"not_allowed"・"no_resolver"・"private"。"""
    if urlsplit(url).scheme.lower() not in ("http", "https"):
        return False, "scheme"
    try:
        scheme, host, userinfo = host_of(url)
    except ValueError:
        return False, "host"
    if userinfo:
        return False, "userinfo"
    if allowed_hosts is not None:
        return (True, "ok") if host in allowed_hosts else (False, "not_allowed")
    ip = ip_of(host)
    if ip is not None:
        ips = [ip]
    elif resolve is None:
        return False, "no_resolver"
    else:
        ips = [ipaddress.ip_address(x) for x in resolve(host)]
        if not ips:
            return False, "host"
    return (True, "ok") if all(is_public(i) for i in ips) else (False, "private")
