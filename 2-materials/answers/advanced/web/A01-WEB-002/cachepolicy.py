"""HTTP のキャッシュの決まり（RFC 9111 のうち、よく使う部分）（A01-WEB-002-H1 の模範解答）。

ヘッダーは {名前: 値} の辞書で受け取る。名前の大文字・小文字は区別しない。
"""

from email.utils import parsedate_to_datetime

HEURISTIC = {200, 203, 204, 206, 300, 301, 308, 404, 405, 410, 414, 501}


def h(headers, name):
    """ヘッダーの値（名前の大文字・小文字を区別しない）。なければ None。"""
    name = name.lower()
    for k, v in headers.items():
        if k.lower() == name:
            return v
    return None


def parse_cc(value):
    """Cache-Control を辞書に：'public, max-age=60, no-cache="x"' → {"public": True, "max-age": "60", "no-cache": "x"}。"""
    out = {}
    for part in (value or "").split(","):
        part = part.strip()
        if not part:
            continue
        k, eq, v = part.partition("=")
        out[k.strip().lower()] = v.strip().strip('"') if eq else True
    return out


def _secs(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return None


def _date(v):
    try:
        return parsedate_to_datetime(v).timestamp()
    except (TypeError, ValueError, IndexError):
        return None


def freshness_lifetime(headers, shared=True):
    """新しいとみなせる秒数。共有キャッシュなら s-maxage、次に max-age、次に Expires−Date、
    次に Last-Modified からの経験則（Date−Last-Modified の10%）。どれもなければ0。"""
    cc = parse_cc(h(headers, "Cache-Control"))
    if shared and _secs(cc.get("s-maxage")) is not None:
        return _secs(cc["s-maxage"])
    if _secs(cc.get("max-age")) is not None:
        return _secs(cc["max-age"])
    exp, date = h(headers, "Expires"), h(headers, "Date")
    if exp is not None:
        e, d = _date(exp), _date(date)
        if e is None or d is None:
            return 0
        return max(0, int(e - d))
    lm, d = _date(h(headers, "Last-Modified")), _date(date)
    if lm is not None and d is not None:
        return max(0, int((d - lm) * 0.1))
    return 0


def current_age(headers, request_time, response_time, now):
    """RFC 9111 4.2.3 の計算で、今の年齢（秒）。"""
    date = _date(h(headers, "Date"))
    age = _secs(h(headers, "Age")) or 0
    apparent = max(0, response_time - date) if date is not None else 0
    corrected = age + (response_time - request_time)
    return max(apparent, corrected) + (now - response_time)


def storable(method, req_headers, status, resp_headers, shared=True):
    """しまってよいか。GET か HEAD、no-store がない、共有キャッシュでは private と、Authorization つきの
    リクエスト（public・s-maxage・must-revalidate がない場合）を除く。状態コードは、経験則で使えるものか、
    max-age・s-maxage・Expires・public があること。"""
    if method not in ("GET", "HEAD"):
        return False
    rq, rs = parse_cc(h(req_headers, "Cache-Control")), parse_cc(h(resp_headers, "Cache-Control"))
    if "no-store" in rq or "no-store" in rs:
        return False
    if shared and "private" in rs:
        return False
    if shared and h(req_headers, "Authorization") is not None and not ({"public", "s-maxage", "must-revalidate"} & set(rs)):
        return False
    explicit = {"max-age", "public"} & set(rs) or (shared and "s-maxage" in rs) or h(resp_headers, "Expires") is not None
    return status in HEURISTIC or bool(explicit)


def needs_validation(resp_headers):
    """no-cache なら、使う前に毎回確かめる。"""
    return "no-cache" in parse_cc(h(resp_headers, "Cache-Control"))


def vary_key(req_headers, resp_headers):
    """Vary に書かれたリクエストのヘッダーの値の組（名前は小文字、並びは名前順）。Vary: * なら None（使い回せない）。"""
    vary = h(resp_headers, "Vary")
    if not vary:
        return ()
    names = sorted({x.strip().lower() for x in vary.split(",") if x.strip()})
    if "*" in names:
        return None
    return tuple((n, (h(req_headers, n) or "").strip()) for n in names)


def conditional_headers(resp_headers):
    """確かめのリクエストに付けるヘッダー：ETag があれば If-None-Match、Last-Modified があれば If-Modified-Since。"""
    out = {}
    if h(resp_headers, "ETag"):
        out["If-None-Match"] = h(resp_headers, "ETag")
    if h(resp_headers, "Last-Modified"):
        out["If-Modified-Since"] = h(resp_headers, "Last-Modified")
    return out


def etag_match(a, b):
    """弱い比べ方：W/ を外して、同じ文字列なら True。"""
    def norm(x):
        x = x.strip()
        return x[2:] if x.startswith("W/") else x
    return a is not None and b is not None and norm(a) == norm(b)
