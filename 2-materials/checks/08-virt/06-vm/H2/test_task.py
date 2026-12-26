"""A01-VIRT-006-H2 のチェック内容。"""

from helpers import load


def allocator(start):
    p = load("paging")
    nxt = [start]

    def alloc():
        nxt[0] += p.PAGE
        return nxt[0]
    return alloc


def test_1_番号():
    p = load("paging")
    va = (3 << 39) | (5 << 30) | (7 << 21) | (9 << 12) | 0x123
    assert [p.index(va, lv, 4) for lv in range(4)] == [3, 5, 7, 9]
    assert [p.index(va, lv, 2) for lv in range(2)] == [7, 9]


def test_2_表を作ってたどる():
    p = load("paging")
    mem = {}
    root = p.build({0: 5, 1: 6, 0x12345: 7}, 4, mem, allocator(0x100000))
    assert p.walk(mem, root, 0x12345 * 4096 + 0x10, 4) == (7 * 4096 + 0x10, 4)
    assert p.walk(mem, root, 4096 + 1, 4) == (6 * 4096 + 1, 4)
    tables = {a // p.PAGE for a in mem}
    assert len(tables) == 5, "上の3段の表は3つのページで共有。いちばん下の段だけ、0・1 用と 0x12345 用の2枚（3 + 2 = 5枚）"
    try:
        p.walk(mem, root, 2 * 4096, 4)
    except p.PageFault:
        pass
    else:
        raise AssertionError("ないページは PageFault")


def test_3_入れ子():
    p = load("paging")
    gmem = {}
    groot = p.build({0x12345: 7}, 4, gmem, allocator(0x10000))
    gpages = {a // p.PAGE for a in gmem} | {groot // p.PAGE, 7}
    hmem = {}
    hroot = p.build({g: g + 1000 for g in gpages}, 4, hmem, allocator(0x900000))
    assert p.nested_walk(gmem, groot, 4, hmem, hroot, 4, 0x12345 * 4096 + 0x10) == ((7 + 1000) * 4096 + 0x10, 24)
    hmem2 = {}
    hroot2 = p.build({g: g + 1000 for g in gpages}, 2, hmem2, allocator(0x900000))
    assert p.nested_walk(gmem, groot, 4, hmem2, hroot2, 2, 0x12345 * 4096)[1] == 14, "(4+1)×(2+1)−1"


def test_4_シャドウ():
    p = load("paging")
    assert p.shadow({0: 5, 1: 6, 2: 9}, {5: 100, 6: 101}) == {0: 100, 1: 101}


def test_5_平均の時間():
    p = load("paging")
    assert p.avg_ns(0.99, 4) == 4.2 and p.avg_ns(0.99, 24) == 20.2 and p.avg_ns(1.0, 24) == 1.0
