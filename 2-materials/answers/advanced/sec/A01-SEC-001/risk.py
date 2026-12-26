"""A01-SEC-001-H2 の模範解答：脅威に点を付け、攻めて確かめた結果と結び、優先順位を決める。"""

ORDER = {"confirmed": 0, "untested": 1, "blocked": 2}


def score(tid, ratings):
    """起こりやすさ × 影響（どちらも 1〜3）。ratings にない脅威は 1 × 1。"""
    r = ratings.get(tid, {})
    return r.get("likelihood", 1) * r.get("impact", 1)


def status(ts, probes):
    """{脅威の id: "confirmed"（攻撃が通った）・"blocked"（試して防げた）・"untested"}。
    1つの脅威を複数の実験で試したら、1つでも通れば confirmed。モデルにない id は無視する。"""
    out = {t["id"]: "untested" for t in ts}
    for p in probes:
        for tid in p["threats"]:
            if tid not in out:
                continue
            if p["attack_worked"]:
                out[tid] = "confirmed"
            elif out[tid] == "untested":
                out[tid] = "blocked"
    return out


def prioritize(ts, ratings, st):
    """[(id, 状態, 点)]。confirmed → untested → blocked の順。同じ状態の中は点の大きい順、同じなら id の順。"""
    rows = [(t["id"], st[t["id"]], score(t["id"], ratings)) for t in ts]
    return sorted(rows, key=lambda r: (ORDER[r[1]], -r[2], r[0]))


def coverage(items, ts):
    """人が書いた脅威の一覧 items（{"title", "element", "stride"}）を、モデルの脅威 ts と比べる。
    {"matched": [合った脅威の id], "invalid": [モデルの脅威に当たらない title], "missed": [誰も挙げなかった脅威の id]}。
    matched と missed は ts の順。element か stride が空、またはその組がモデルにないものは invalid。"""
    ids = {t["id"] for t in ts}
    hit, invalid = set(), []
    for it in items:
        tid = f"{it.get('element')}-{it.get('stride')}"
        if it.get("element") and it.get("stride") and tid in ids:
            hit.add(tid)
        else:
            invalid.append(it["title"])
    return {"matched": [t["id"] for t in ts if t["id"] in hit], "invalid": invalid,
            "missed": [t["id"] for t in ts if t["id"] not in hit]}


def compare(before, after):
    """2つの版の実験の結果（probes のリスト）を比べ、{"fixed": [...], "still_open": [...], "new": [...]}（実験の名前の順）。
    fixed：前は通って後は防げた。still_open：後も通った。new：前は防げて後は通った。"""
    b = {p["probe"]: p["attack_worked"] for p in before}
    a = {p["probe"]: p["attack_worked"] for p in after}
    names = sorted(set(a) & set(b))
    return {"fixed": [n for n in names if b[n] and not a[n]], "still_open": [n for n in names if a[n]],
            "new": [n for n in names if a[n] and not b[n]]}
