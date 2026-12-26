"""BGP の考え方（経路ベクトル）を、ラウンドごとにまねる（A01-NET-007-H2 の模範解答）。

本物の BGP とは違い、全部の AS が同時に、前のラウンドで隣から受け取った経路だけを見て選ぶ。
"""

import ipaddress

PREF = {"origin": 400, "customer": 300, "peer": 200, "provider": 100}
FLIP = {"customer": "provider", "provider": "customer", "peer": "peer"}


class Net:
    def __init__(self):
        self.rel = {}            # rel[a][b]：a から見た b（"customer"・"peer"・"provider"）
        self.origins = {}        # 接頭辞 -> 出している AS の集合
        self.export_all = set()  # 出してはいけない経路まで、全部の隣に出す AS
        self.rib = {}            # rib[a][接頭辞] = {"path": [...], "from": 隣 or None}

    def add_as(self, asn):
        self.rel.setdefault(asn, {})
        self.rib.setdefault(asn, {})

    def link(self, a, b, rel):
        """rel は a から見た b。"customer"（b は a のお客さん）・"peer"・"provider"。"""
        if rel not in FLIP:
            raise ValueError(f"知らない関係：{rel}")
        if a == b:
            raise ValueError("自分とはつなげない")
        self.add_as(a)
        self.add_as(b)
        self.rel[a][b] = rel
        self.rel[b][a] = FLIP[rel]

    def unlink(self, a, b):
        self.rel[a].pop(b, None)
        self.rel[b].pop(a, None)

    def announce(self, asn, prefix):
        self.add_as(asn)
        self.origins.setdefault(str(ipaddress.ip_network(prefix)), set()).add(asn)

    def withdraw(self, asn, prefix):
        self.origins.get(str(ipaddress.ip_network(prefix)), set()).discard(asn)

    def _kind(self, asn, route):
        return "origin" if route["from"] is None else self.rel[asn][route["from"]]

    def exports(self, asn, prefix, to):
        """asn が、隣の to に、今の最良の経路を出すか。お客さんから来た経路と自分の経路は全員に、
        それ以外（ピア・上流から来た経路）はお客さんにだけ。export_all の AS は全員に出す。"""
        r = self.rib[asn].get(prefix)
        if r is None or r["from"] == to:
            return False
        if r["from"] is not None and r["from"] not in self.rel[asn]:
            return False                             # 線が切れた隣から来た経路は、もう使えない
        if asn in self.export_all:
            return True
        return self._kind(asn, r) in ("origin", "customer") or self.rel[asn][to] == "customer"

    def _choose(self, asn, prefix, old):
        if asn in self.origins.get(prefix, ()):
            return {"path": [asn], "from": None}
        cands = []
        for nb in self.rel[asn]:
            r = old[nb].get(prefix)
            if r is None or asn in r["path"]:
                continue
            if not self._exports_old(nb, prefix, asn, old):
                continue
            cands.append((-PREF[self.rel[asn][nb]], len(r["path"]) + 1, nb, [asn] + r["path"]))
        if not cands:
            return None
        _p, _l, nb, path = min(cands)
        return {"path": path, "from": nb}

    def _exports_old(self, nb, prefix, to, old):
        saved = self.rib
        self.rib = old
        try:
            return self.exports(nb, prefix, to)
        finally:
            self.rib = saved

    def step(self):
        """1ラウンド進める。変わった (AS, 接頭辞) の数を返す。"""
        old = {a: dict(t) for a, t in self.rib.items()}
        changed = 0
        prefixes = set(self.origins) | {p for t in old.values() for p in t}
        for asn in self.rel:
            for p in prefixes:
                new = self._choose(asn, p, old)
                if new != old[asn].get(p):
                    changed += 1
                if new is None:
                    self.rib[asn].pop(p, None)
                else:
                    self.rib[asn][p] = new
        return changed

    def run(self, max_rounds=100):
        """変わらなくなるまで進め、かかったラウンドの数を返す（変化がなかった最後のラウンドは数えない）。"""
        for i in range(max_rounds):
            if self.step() == 0:
                return i
        raise RuntimeError("落ち着かない")

    def best(self, asn, prefix):
        return self.rib[asn].get(str(ipaddress.ip_network(prefix)))

    def lookup(self, asn, addr):
        """いちばん長く一致する接頭辞で、(接頭辞, 経路) を返す。なければ None。"""
        a = ipaddress.ip_address(addr)
        hits = [(ipaddress.ip_network(p).prefixlen, p, r) for p, r in self.rib[asn].items()
                if a.version == ipaddress.ip_network(p).version and a in ipaddress.ip_network(p)]
        if not hits:
            return None
        _l, p, r = max(hits, key=lambda h: h[0])
        return p, r
