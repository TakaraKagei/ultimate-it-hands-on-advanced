"""A01-VIRT-004-H1 の模範解答：小さな API サーバー（保存・版・見張り・ラベルの選び方）。

Kubernetes の API の考え方（resourceVersion・409 Conflict・watch・410 Gone・ラベルセレクタ）をまねる。
"""

import copy
import re


class Conflict(Exception):
    """古い resourceVersion で更新しようとした（HTTP 409 のつもり）。"""


class Gone(Exception):
    """見張りを始める版が古すぎて、出来事が残っていない（HTTP 410 のつもり）。"""


class NotFound(KeyError):
    pass


class AlreadyExists(Exception):
    pass


def _split(selector):
    """カンマで分ける。ただしかっこの中のカンマでは分けない。"""
    parts, depth, cur = [], 0, ""
    for ch in selector:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def parse_selector(selector):
    """"app=web,tier!=db,env in (prod,stg),!canary,team" を [(key, op, values)] に。
    op は "=", "!=", "in", "notin", "exists", "!exists"。"==" は "=" と同じ。"""
    out = []
    for p in _split(selector or ""):
        m = re.fullmatch(r"([\w./-]+)\s+(in|notin)\s+\(([^)]*)\)", p)
        if m:
            out.append((m.group(1), m.group(2), tuple(v.strip() for v in m.group(3).split(",") if v.strip())))
            continue
        m = re.fullmatch(r"([\w./-]+)\s*(==|!=|=)\s*([\w./-]*)", p)
        if m:
            out.append((m.group(1), "=" if m.group(2) == "==" else m.group(2), (m.group(3),)))
            continue
        m = re.fullmatch(r"(!?)\s*([\w./-]+)", p)
        if m:
            out.append((m.group(2), "!exists" if m.group(1) else "exists", ()))
            continue
        raise ValueError(f"読めないセレクタ: {p}")
    return out


def match(selector, labels):
    """ラベルがセレクタに合うか。条件は全部そろう（AND）必要がある。!= と notin は、キーがなくても合う。"""
    labels = labels or {}
    for k, op, vals in parse_selector(selector):
        has, v = k in labels, labels.get(k)
        if op == "=":
            ok = has and v == vals[0]
        elif op == "!=":
            ok = v != vals[0]
        elif op == "in":
            ok = has and v in vals
        elif op == "notin":
            ok = v not in vals
        else:
            ok = has if op == "exists" else not has
        if not ok:
            return False
    return True


class Store:
    """オブジェクトは {"kind", "metadata": {"name", "labels", ...}, ...} の辞書。kind と name で1つに決まる。"""

    def __init__(self):
        self.rv = 0
        self.objs = {}
        self.events = []          # (rv, type, kind, object)
        self.oldest = 0           # これより前の版の出来事は残っていない

    def _bump(self, typ, obj):
        self.rv += 1
        obj["metadata"]["resourceVersion"] = str(self.rv)
        self.events.append((self.rv, typ, obj["kind"], copy.deepcopy(obj)))
        return copy.deepcopy(obj)

    def create(self, obj):
        key = (obj["kind"], obj["metadata"]["name"])
        if key in self.objs:
            raise AlreadyExists(key)
        obj = copy.deepcopy(obj)
        obj["metadata"]["uid"] = f"uid-{self.rv + 1}"
        self.objs[key] = obj
        return self._bump("ADDED", obj)

    def get(self, kind, name):
        if (kind, name) not in self.objs:
            raise NotFound((kind, name))
        return copy.deepcopy(self.objs[(kind, name)])

    def update(self, obj):
        key = (obj["kind"], obj["metadata"]["name"])
        if key not in self.objs:
            raise NotFound(key)
        cur = self.objs[key]
        if obj["metadata"].get("resourceVersion") != cur["metadata"]["resourceVersion"]:
            raise Conflict(f"{key}: 版 {obj['metadata'].get('resourceVersion')} は古い（今は {cur['metadata']['resourceVersion']}）")
        obj = copy.deepcopy(obj)
        obj["metadata"]["uid"] = cur["metadata"]["uid"]
        self.objs[key] = obj
        return self._bump("MODIFIED", obj)

    def delete(self, kind, name):
        if (kind, name) not in self.objs:
            raise NotFound((kind, name))
        obj = self.objs.pop((kind, name))
        return self._bump("DELETED", obj)

    def list(self, kind, selector=None):
        """(名前の順のオブジェクトのリスト, いまの版の文字列)。"""
        items = [copy.deepcopy(o) for (k, _), o in sorted(self.objs.items()) if k == kind
                 and match(selector, o["metadata"].get("labels"))]
        return items, str(self.rv)

    def watch(self, kind, since):
        """since（版の文字列）より後の出来事 [{"type", "object"}]。古すぎれば Gone。"""
        since = int(since)
        if since < self.oldest:
            raise Gone(f"版 {since} の出来事はもう残っていない（いちばん古いのは {self.oldest}）")
        return [{"type": t, "object": copy.deepcopy(o)} for rv, t, k, o in self.events if rv > since and k == kind]

    def compact(self, keep):
        """新しい keep 個の出来事だけ残す。"""
        drop = self.events[:-keep] if keep else self.events[:]
        self.events = self.events[len(drop):]
        if drop:
            self.oldest = drop[-1][0]
