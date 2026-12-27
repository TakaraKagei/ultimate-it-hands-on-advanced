"""Raft を、時間を進めながら動かす練習用のシミュレーター。規則の部分は、自分で作った vote.py と replicate.py を使う。

ネットワーク：1 通 5〜15 ミリ秒で届く。分断と、台が止まる・戻るを起こせる。
安全の確かめ：
  - 同じ term にリーダーが 2 台いたら「選挙の安全」違反
  - 一度確定した番号の項目が、あとで別のものに変わったら「確定の安全」違反（確定したはずの注文が消えた）
"""

import heapq
import random


class Node:
    def __init__(self, nid, ids, sim):
        self.id, self.ids, self.sim = nid, ids, sim
        self.term, self.voted_for, self.log = 0, None, []
        self.role, self.commit, self.votes = "follower", 0, set()
        self.next, self.match = {}, {}
        self.alive = True
        self.reset_timer()

    def last(self):
        return (self.log[-1]["term"] if self.log else 0), len(self.log)

    def reset_timer(self):
        self.deadline = self.sim.now + self.sim.vote.election_timeout(self.sim.rnd, *self.sim.timeout)

    def step_down(self, term):
        if term > self.term:
            self.term, self.voted_for = term, None
        if self.role != "follower":
            self.role = "follower"
            self.reset_timer()

    # 時間が来たとき
    def tick(self):
        if not self.alive:
            return
        if self.role == "leader":
            if self.sim.now >= self.deadline:
                for p in self.ids:
                    if p != self.id:
                        self.send_append(p)
                self.deadline = self.sim.now + self.sim.heartbeat
        elif self.sim.now >= self.deadline:
            self.term += 1
            self.role, self.voted_for, self.votes = "candidate", self.id, {self.id}
            self.sim.stats["elections"] += 1
            self.reset_timer()
            lt, li = self.last()
            for p in self.ids:
                if p != self.id:
                    self.sim.send(self.id, p, {"type": "RV", "term": self.term, "candidate": self.id, "last_term": lt, "last_index": li})

    def send_append(self, p):
        ni = self.next.get(p, len(self.log) + 1)
        prev = ni - 1
        self.sim.send(self.id, p, {"type": "AE", "term": self.term, "leader": self.id, "prev_index": prev,
                                   "prev_term": self.log[prev - 1]["term"] if prev > 0 else 0,
                                   "entries": self.log[prev:], "leader_commit": self.commit})

    def become_leader(self):
        self.role = "leader"
        self.next = {p: len(self.log) + 1 for p in self.ids if p != self.id}
        self.match = {p: 0 for p in self.ids if p != self.id}
        self.sim.leader_elected(self)
        self.deadline = self.sim.now          # すぐ、空の AppendEntries を送る

    # 受け取ったとき
    def handle(self, frm, m):
        if not self.alive:
            return
        if m["term"] > self.term:
            self.step_down(m["term"])
        t = m["type"]
        if t == "RV":
            lt, li = self.last()
            ok, term, voted = self.sim.vote.on_request_vote(
                {"term": self.term, "voted_for": self.voted_for, "last_term": lt, "last_index": li}, m)
            self.term, self.voted_for = term, voted
            if ok:
                self.reset_timer()
            self.sim.send(self.id, frm, {"type": "RVR", "term": self.term, "granted": ok})
        elif t == "RVR":
            if self.role == "candidate" and m["term"] == self.term and m["granted"]:
                self.votes.add(frm)
                if len(self.votes) >= self.sim.vote.majority(len(self.ids)):
                    self.become_leader()
        elif t == "AE":
            if m["term"] < self.term:
                self.sim.send(self.id, frm, {"type": "AER", "term": self.term, "ok": False, "match": 0})
                return
            if self.role != "follower":
                self.role = "follower"
            self.reset_timer()
            ok, new = self.sim.rep.on_append_entries(self.log, m["prev_index"], m["prev_term"], m["entries"])
            match = 0
            if ok:
                self.log = new
                match = m["prev_index"] + len(m["entries"])
                if m["leader_commit"] > self.commit:
                    self.commit = min(m["leader_commit"], match)
                    self.sim.committed(self)
            self.sim.send(self.id, frm, {"type": "AER", "term": self.term, "ok": ok, "match": match})
        elif t == "AER":
            if self.role != "leader" or m["term"] != self.term:
                return
            if m["ok"]:
                self.match[frm] = max(self.match[frm], m["match"])
                self.next[frm] = self.match[frm] + 1
                c = self.sim.rep.commit_index(self.match, self.log, self.term, len(self.ids), self.commit)
                if c > self.commit:
                    self.commit = c
                    self.sim.committed(self)
            else:
                self.next[frm] = max(1, self.next[frm] - 1)
                self.send_append(frm)


class Sim:
    def __init__(self, vote, rep, n=5, seed=1, timeout=(150, 300), heartbeat=50, delay=(5, 15)):
        self.vote, self.rep = vote, rep
        self.rnd = random.Random(seed)
        self.now, self.q, self.seq = 0.0, [], 0
        self.timeout, self.heartbeat, self.delay = timeout, heartbeat, delay
        self.cut = set()                       # 分断で切り離された台
        self.stats = {"elections": 0}
        self.leaders = {}                      # term → 台
        self.first_leader_at = None
        self.violations = {"election": 0, "commit": 0}
        self.truth = {}                        # 確定した番号 → (term, cmd)
        self.ids = [f"n{i}" for i in range(n)]
        self.nodes = {i: Node(i, self.ids, self) for i in self.ids}
        self.cmd = 0

    def send(self, frm, to, m):
        d = self.rnd.uniform(*self.delay)
        self.seq += 1
        heapq.heappush(self.q, (self.now + d, self.seq, frm, to, m))

    def reachable(self, a, b):
        return (a in self.cut) == (b in self.cut)

    def leader_elected(self, node):
        other = self.leaders.get(node.term)
        if other is not None and other != node.id:
            self.violations["election"] += 1
        self.leaders[node.term] = node.id
        if self.first_leader_at is None:
            self.first_leader_at = self.now

    def committed(self, node):
        for i in range(1, node.commit + 1):
            e = node.log[i - 1]
            key = (e["term"], e["cmd"])
            if i in self.truth and self.truth[i] != key:
                self.violations["commit"] += 1
                self.truth[i] = key
            self.truth.setdefault(i, key)

    def leader(self):
        ls = [n for n in self.nodes.values() if n.alive and n.role == "leader" and n.id not in self.cut]
        return max(ls, key=lambda n: n.term) if ls else None

    def client(self):
        """生きていて、切り離されていないリーダーに、注文を 1 つ渡す。"""
        ld = self.leader()
        if ld is None:
            return False
        self.cmd += 1
        ld.log.append({"term": ld.term, "cmd": f"注文{self.cmd}"})
        return True

    def run(self, until, step=1.0, client_every=None, events=()):
        events = sorted(events)
        next_client = client_every
        while self.now < until:
            self.now += step
            while events and events[0][0] <= self.now:
                _, fn = events.pop(0)
                fn(self)
            while self.q and self.q[0][0] <= self.now:
                _, _, frm, to, m = heapq.heappop(self.q)
                if self.reachable(frm, to) and self.nodes[frm].alive:
                    self.nodes[to].handle(frm, m)
            for n in self.nodes.values():
                n.tick()
            if client_every and self.now >= next_client:
                self.client()
                next_client += client_every
        return self

    # できごと
    def crash(self, nid):
        self.nodes[nid].alive = False

    def restart(self, nid):
        n = self.nodes[nid]
        n.alive, n.role, n.votes = True, "follower", set()
        n.reset_timer()
