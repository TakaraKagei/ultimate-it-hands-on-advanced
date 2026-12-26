"""A01-CLOUD-002-H1 の模範解答：IAM の文（Statement）が、要求に当てはまるかを判定する。

根拠（AWS IAM ユーザーガイド）：
- 操作の名前は大文字小文字を区別しない。Resource の * は何文字でも、? は1文字
- 条件のキーが要求にないとき、条件は偽。ただし否定の演算子（StringNotEquals など）は真、...IfExists は真
- 演算子どうし・キーどうしは AND、1つのキーの複数の値は OR（否定の演算子では NOR）
- ForAllValues はキーがないと真、ForAnyValue はキーがないと偽
- 方針の変数 ${...} は Resource と文字列の条件で使える。値がなければ一致しない
"""

import ipaddress
import re
from datetime import datetime

VAR = re.compile(r"\$\{([^}]+)\}")


def like(pattern, value, ignore_case=False):
    """* は何文字でも（0文字も）、? はちょうど1文字。"""
    rx = "".join(".*" if ch == "*" else "." if ch == "?" else re.escape(ch) for ch in pattern)
    return re.fullmatch(rx, value, re.S | (re.I if ignore_case else 0)) is not None


def substitute(text, ctx):
    """${キー} を ctx の値に置きかえる。値がないキーが1つでもあれば None。"""
    missing = False

    def rep(m):
        nonlocal missing
        v = ctx.get(m.group(1))
        if v is None or isinstance(v, list):
            missing = True
            return ""
        return str(v)

    out = VAR.sub(rep, text)
    return None if missing else out


def _date(s):
    s = str(s)
    if re.fullmatch(r"\d+", s):
        return float(s)
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _ip(req, pol):
    try:
        return ipaddress.ip_address(req) in ipaddress.ip_network(pol, strict=False)
    except ValueError:
        return False


# 演算子の基本の名前 → (比べ方, 否定か)
BASE = {
    "StringEquals": (lambda r, p: r == p, False),
    "StringNotEquals": (lambda r, p: r == p, True),
    "StringEqualsIgnoreCase": (lambda r, p: r.lower() == p.lower(), False),
    "StringNotEqualsIgnoreCase": (lambda r, p: r.lower() == p.lower(), True),
    "StringLike": (lambda r, p: like(p, r), False),
    "StringNotLike": (lambda r, p: like(p, r), True),
    "ArnEquals": (lambda r, p: like(p, r), False),
    "ArnLike": (lambda r, p: like(p, r), False),
    "ArnNotEquals": (lambda r, p: like(p, r), True),
    "ArnNotLike": (lambda r, p: like(p, r), True),
    "NumericEquals": (lambda r, p: float(r) == float(p), False),
    "NumericNotEquals": (lambda r, p: float(r) == float(p), True),
    "NumericLessThan": (lambda r, p: float(r) < float(p), False),
    "NumericLessThanEquals": (lambda r, p: float(r) <= float(p), False),
    "NumericGreaterThan": (lambda r, p: float(r) > float(p), False),
    "NumericGreaterThanEquals": (lambda r, p: float(r) >= float(p), False),
    "DateEquals": (lambda r, p: _date(r) == _date(p), False),
    "DateNotEquals": (lambda r, p: _date(r) == _date(p), True),
    "DateLessThan": (lambda r, p: _date(r) < _date(p), False),
    "DateLessThanEquals": (lambda r, p: _date(r) <= _date(p), False),
    "DateGreaterThan": (lambda r, p: _date(r) > _date(p), False),
    "DateGreaterThanEquals": (lambda r, p: _date(r) >= _date(p), False),
    "Bool": (lambda r, p: str(r).lower() == str(p).lower(), False),
    "IpAddress": (_ip, False),
    "NotIpAddress": (_ip, True),
}
STRINGY = ("String", "Arn")       # 方針の変数を使える演算子


def parse_op(op):
    """"ForAllValues:StringLikeIfExists" → ("ForAllValues", "StringLike", True)。"""
    qual = None
    if ":" in op:
        qual, op = op.split(":", 1)
    if_exists = op.endswith("IfExists") and op != "IfExists"
    if if_exists:
        op = op[: -len("IfExists")]
    if op != "Null" and op not in BASE:
        raise ValueError(f"知らない演算子：{op}")
    return qual, op, if_exists


def cond(op, key, values, ctx):
    """1つの演算子・1つのキーの条件。values は方針に書いた値（文字列か、そのリスト）。"""
    qual, base, if_exists = parse_op(op)
    pv = values if isinstance(values, list) else [values]
    present = key in ctx and ctx[key] is not None
    if base == "Null":
        return (str(pv[0]).lower() == "true") == (not present)
    if not present:
        if if_exists or qual == "ForAllValues":
            return True
        if qual == "ForAnyValue":
            return False
        return BASE[base][1]                     # 否定の演算子だけ真
    if base.startswith(STRINGY):
        pv = [s for s in (substitute(str(p), ctx) for p in pv) if s is not None]
    fn, negated = BASE[base]
    rv = ctx[key] if isinstance(ctx[key], list) else [ctx[key]]

    def hit(r):
        m = any(fn(str(r), str(p)) for p in pv)  # 方針の値どうしは OR
        return not m if negated else m           # 否定は NOR

    if qual == "ForAllValues":
        return all(hit(r) for r in rv)
    return any(hit(r) for r in rv)


def conditions(block, ctx):
    """Condition の全部（演算子どうし・キーどうしは AND）。"""
    return all(cond(op, k, v, ctx) for op, kv in (block or {}).items() for k, v in kv.items())


def _list(x):
    return x if isinstance(x, list) else [x]


def statement_applies(stmt, req):
    """Action/NotAction・Resource/NotResource・Condition がすべて当てはまるか（Principal は見ない）。
    req は {"action", "resource", "context"}。"""
    ctx = req["context"]
    act = req["action"]
    if "Action" in stmt:
        if not any(like(p, act, ignore_case=True) for p in _list(stmt["Action"])):
            return False
    elif any(like(p, act, ignore_case=True) for p in _list(stmt.get("NotAction", []))):
        return False

    def res_hit(patterns):
        for p in _list(patterns):
            s = substitute(p, ctx)
            if s is not None and like(s, req["resource"]):
                return True
        return False

    if "Resource" in stmt:
        if not res_hit(stmt["Resource"]):
            return False
    elif "NotResource" in stmt and res_hit(stmt["NotResource"]):
        return False
    return conditions(stmt.get("Condition"), ctx)
