"""A01-CLOUD-001-H1 の模範解答：可用性を計算し、弱いところを見つける。

直列（どれか1つでも止まると止まる）はかけ算、並列（全部止まったときだけ止まる）は 1 − 止まる割合のかけ算
（AWS の Reliability Pillar の Availability の考え方）。
"""

import math


def from_mtbf(mtbf_h, mttr_h):
    """壊れるまでの平均の時間と、直すまでの平均の時間から、使える割合。"""
    return mtbf_h / (mtbf_h + mttr_h)


def serial(*avs):
    return math.prod(avs)


def parallel(*avs):
    return 1 - math.prod(1 - a for a in avs)


def downtime_minutes(a, days=30):
    return round((1 - a) * days * 24 * 60, 1)


def nines(a):
    """"9" がいくつ並ぶか（0.999 → 3、0.9995 → 3）。"""
    if a >= 1:
        return math.inf
    return math.floor(-math.log10(1 - a) + 1e-9)


SPECIAL = {"global", "external"}   # ゾーンの故障を受けないもの（ここでは、外の会社やグローバルなサービスとして扱う）


def component(c, zone_av):
    """1つの部品の可用性。同じゾーンの台は、そのゾーンが止まるといっしょに止まる。
    ゾーンが global・external のものは、ゾーンの故障を受けない。"""
    a = c["availability"]
    groups = {}
    for z in c["zones"]:
        groups[z] = groups.get(z, 0) + 1
    down = 1.0
    for z, k in groups.items():
        alive = 1 - (1 - a) ** k
        down *= 1 - (alive if z in SPECIAL else zone_av * alive)
    return 1 - down


def system(arch):
    """path の部品を直列につないだ全体の可用性。"""
    return serial(*(component(arch["components"][n], arch["zone_availability"]) for n in arch["path"]))


def spof(arch):
    """1つの場所が止まると全体が止まる部品（path の順）：台が1つの部品と、全部の台が同じゾーンにある部品。
    global・external は数えない。"""
    out = []
    for n in arch["path"]:
        zs = set(arch["components"][n]["zones"])
        if len(zs) == 1 and not zs <= SPECIAL:
            out.append(n)
    return out


def best_upgrade(arch, new_zone="b"):
    """path の各部品に、new_zone の台を1つ足したときの全体の可用性。[(名前, 可用性)] を良い順に（同じなら名前の順）。
    global・external の部品は足せないので入れない。"""
    out = []
    for n in arch["path"]:
        c = arch["components"][n]
        if set(c["zones"]) <= SPECIAL:
            continue
        new = {**arch, "components": {**arch["components"], n: {**c, "replicas": c["replicas"] + 1, "zones": c["zones"] + [new_zone]}}}
        out.append((n, system(new)))
    return sorted(out, key=lambda x: (-x[1], x[0]))
