"""A01-AIDEV-008-H1 のチェック内容。"""

from helpers import TARGET, load

F = TARGET / "fixtures"


def _t(i, days, deps, area="api"):
    return {"id": i, "title": i, "days": days, "deps": deps, "area": area}


def test_1_AIの計画の問題():
    p = load("plan")
    codes = {(c, t) for c, t, _ in p.validate(p.load(F / "ai_plan.json"))}
    assert ("missing-dep", "T11") in codes
    assert ("too-big", "T5") in codes and ("too-big", "T6") in codes
    assert ("big-bang", "T10") in codes
    assert any(c == "cycle" for c, _ in codes)


def test_2_輪を見つける():
    p = load("plan")
    cyc = p.find_cycle([_t("A", 1, ["C"]), _t("B", 1, ["A"]), _t("C", 1, ["B"]), _t("D", 1, [])])
    assert cyc[0] == cyc[-1] and set(cyc) == {"A", "B", "C"}
    assert p.find_cycle([_t("A", 1, []), _t("B", 1, ["A"])]) is None


def test_3_並べる():
    p = load("plan")
    tasks = [_t("C", 1, ["A", "B"]), _t("B", 1, []), _t("A", 1, []), _t("D", 1, ["C"])]
    assert p.topo(tasks) == ["A", "B", "C", "D"]
    for bad in ([_t("A", 1, ["B"]), _t("B", 1, ["A"])], [_t("A", 1, ["Z"])]):
        try:
            p.topo(bad)
        except ValueError:
            continue
        raise AssertionError("輪や計画にない依存は ValueError にしてください")


def test_4_いちばん長い鎖():
    p = load("plan")
    tasks = [_t("A", 2, []), _t("B", 5, ["A"]), _t("C", 1, ["A"]), _t("D", 2, ["B", "C"])]
    assert p.critical_path(tasks) == (9, ["A", "B", "D"])
    v2 = p.load(F / "plan_v2.json")
    assert p.validate(v2) == []
    assert p.critical_path(v2)[0] == 22


def test_5_人数と日数():
    p = load("plan")
    v2 = p.load(F / "plan_v2.json")
    got = {w: p.schedule(v2, w)[0] for w in (1, 2, 3, 6)}
    assert got[1] == sum(t["days"] for t in v2) == 36
    assert got[2] == 25 and got[3] == 22 and got[6] == 22
    _, sched = p.schedule(v2, 2)
    end = {s["id"]: s["end"] for s in sched}
    start = {s["id"]: s["start"] for s in sched}
    for t in v2:
        assert all(end[d] <= start[t["id"]] for d in t["deps"]), f"{t['id']} が依存より先に始まっています"
    for w in (1, 2):
        mine = sorted((s["start"], s["end"]) for s in sched if s["worker"] == w)
        assert all(a[1] <= b[0] for a, b in zip(mine, mine[1:])), "1 人が同時に 2 つの仕事をしています"
