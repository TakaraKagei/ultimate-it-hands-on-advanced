"""ページ分け（A01-WEB-003-H1 の模範解答）。

注文は、新しい順（created の大きい順、同じなら id の大きい順）に並べる。
"""

import base64
import binascii
import json


def encode_cursor(values):
    """辞書 → URL に入れられる文字列（JSON を base64url、末尾の = は外す）。"""
    raw = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(s):
    """encode_cursor の逆。読めなければ ValueError。"""
    try:
        raw = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
        v = json.loads(raw)
    except (binascii.Error, ValueError, UnicodeDecodeError) as e:
        raise ValueError(f"読めないカーソル：{s!r}") from e
    if not isinstance(v, dict) or set(v) != {"created", "id"}:
        raise ValueError(f"読めないカーソル：{s!r}")
    return v


def _key(r):
    return (r["created"], r["id"])


def offset_page(rows, offset, limit):
    """rows（新しい順に並べ直す）の offset 番目から limit 件。(ページ, 次の offset か None)。"""
    s = sorted(rows, key=_key, reverse=True)
    page = s[offset:offset + limit]
    nxt = offset + limit if offset + limit < len(s) else None
    return page, nxt


def keyset_page(rows, limit, cursor=None):
    """カーソルより古いものから limit 件。(ページ, 次のカーソルか None)。"""
    s = sorted(rows, key=_key, reverse=True)
    if cursor is not None:
        c = decode_cursor(cursor)
        s = [r for r in s if _key(r) < (c["created"], c["id"])]
    page = s[:limit]
    nxt = encode_cursor({"created": page[-1]["created"], "id": page[-1]["id"]}) if len(s) > limit else None
    return page, nxt


def offset_sql(limit, offset):
    return ("SELECT id, created, store, total FROM orders ORDER BY created DESC, id DESC LIMIT ? OFFSET ?",
            (limit, offset))


def keyset_sql(limit, cursor=None):
    """(SQL, パラメータ)。次のページがあるかを知るため、limit+1 件取る。"""
    if cursor is None:
        return ("SELECT id, created, store, total FROM orders ORDER BY created DESC, id DESC LIMIT ?", (limit + 1,))
    c = decode_cursor(cursor)
    return ("SELECT id, created, store, total FROM orders WHERE (created, id) < (?, ?) "
            "ORDER BY created DESC, id DESC LIMIT ?", (c["created"], c["id"], limit + 1))
