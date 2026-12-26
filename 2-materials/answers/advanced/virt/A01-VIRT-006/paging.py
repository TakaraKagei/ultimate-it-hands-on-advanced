"""A01-VIRT-006-H2 の模範解答：多段のページテーブルと、入れ子のページング（ゲスト → ホスト）。

物理メモリは {アドレス: 値} の辞書。ページは 4096 バイト、各段の表は 512 個の項目（1項目 8 バイト）。
仮想アドレスの下 12 ビットがページの中の位置、その上に 9 ビットずつ、段ごとの番号が並ぶ（上の段が先）。
"""

PAGE = 4096
ENTRIES = 512


class PageFault(Exception):
    pass


def index(vaddr, level, levels):
    """level 段目（0 がいちばん上）の番号。"""
    return (vaddr >> (12 + 9 * (levels - 1 - level))) & (ENTRIES - 1)


def build(mapping, levels, mem, alloc):
    """mapping {仮想ページの番号: 物理ページの番号} の表を mem に作り、いちばん上の表のアドレスを返す。
    alloc() は、表を置く新しいページのアドレスを返す関数。項目の値は、次の段の表のアドレスか、最後の段では物理ページのアドレス。"""
    root = alloc()
    for vpage, frame in sorted(mapping.items()):
        vaddr, base = vpage * PAGE, root
        for lv in range(levels):
            slot = base + index(vaddr, lv, levels) * 8
            if lv == levels - 1:
                mem[slot] = frame * PAGE
            else:
                if slot not in mem:
                    mem[slot] = alloc()
                base = mem[slot]
    return root


def walk(mem, root, vaddr, levels):
    """(物理アドレス, メモリを読んだ回数)。項目がなければ PageFault。"""
    base, refs = root, 0
    for lv in range(levels):
        slot = base + index(vaddr, lv, levels) * 8
        refs += 1
        if slot not in mem:
            raise PageFault(hex(vaddr))
        base = mem[slot]
    return base + (vaddr & (PAGE - 1)), refs


def nested_walk(gmem, groot, glevels, hmem, hroot, hlevels, gva):
    """ゲストの仮想アドレス → ゲストの物理アドレス → ホストの物理アドレス。(ホストの物理アドレス, 読んだ回数)。
    ゲストの表の項目のアドレス（ゲストの物理アドレス）を読むたびに、まずホストの表でたどり（hlevels 回）、それから項目を読む（1回）。
    ゲストの表の中身は gmem（ゲストの物理アドレスで引く）にある。最後のゲストの物理アドレスも、ホストの表でたどる。"""
    base, refs = groot, 0
    for lv in range(glevels):
        slot = base + index(gva, lv, glevels) * 8
        _, r = walk(hmem, hroot, slot, hlevels)
        refs += r + 1
        if slot not in gmem:
            raise PageFault(hex(gva))
        base = gmem[slot]
    gpa = base + (gva & (PAGE - 1))
    hpa, r = walk(hmem, hroot, gpa, hlevels)
    return hpa, refs + r


def shadow(gmap, hmap):
    """シャドウページテーブルの中身：ゲストの仮想ページ → ホストの物理ページ（ゲストの物理ページがホストにないものは入れない）。"""
    return {v: hmap[g] for v, g in sorted(gmap.items()) if g in hmap}


def avg_ns(hit_rate, walk_refs, mem_ns=80, tlb_ns=1):
    """1回の変換の平均の時間：TLB に当たれば tlb_ns、外れれば tlb_ns + walk_refs × mem_ns。"""
    return round(tlb_ns + (1 - hit_rate) * walk_refs * mem_ns, 2)
