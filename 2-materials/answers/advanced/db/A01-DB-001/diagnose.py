"""実行計画から、よくある遅さの原因を見つける（A01-DB-001-H2 の模範解答）。"""

import re
from dataclasses import dataclass

from plan import label, misestimate, nodes, num

SEQ = ("Seq Scan", "Parallel Seq Scan")
COLUMN = re.compile(r"\((?:\w+\.)?(\w+) (?:=|<>|<=|>=|<|>|~~\*?|!~~) ")
WRAPPED = re.compile(r"\)::[\w ]+? (?:=|<>|<=|>=|<|>) |\b(?!AND\b|OR\b|NOT\b)\w+\((?:\w+\.)?\w+[,)]")
ORDER = ["seq-scan", "function-on-column", "misestimate", "join-filter", "sort-disk"]


@dataclass
class Finding:
    code: str
    node: int
    message: str


def filter_columns(text):
    """Filter の文字列から、比べている列の名前（重なりなし・名前の順）。関数や型変換の中の列は含めない。"""
    return sorted(set(COLUMN.findall(text or "")))


def diagnose(top):
    ns = nodes(top)
    found = []
    bad = {n["id"] for n in ns if misestimate(n) >= 10 and max(n["est_rows"], n["rows"]) * n["loops"] >= 1000}
    for n in ns:
        raw = n["raw"]
        if n["type"] in SEQ:
            removed = raw.get("Rows Removed by Filter", 0) * n["loops"]
            kept = n["rows"] * n["loops"]
            if removed >= 10000 and removed / (removed + kept) >= 0.9:
                cols = filter_columns(raw.get("Filter"))
                share = removed / (removed + kept)
                found.append(Finding("seq-scan", n["id"],
                                     f"{label(n)} が {share:.2%} の行を読んで捨てています。"
                                     f"索引の候補：{', '.join(cols) if cols else '（Filter の列）'}"))
                if WRAPPED.search(raw.get("Filter", "")):
                    found.append(Finding("function-on-column", n["id"],
                                         "列を関数や型変換で包んで比べているので、列の索引が使えません。"
                                         "列をそのまま範囲で比べる形に書きかえます"))
        if n["id"] in bad and not any(m["id"] in bad for m in descendants(ns, n["id"])):
            found.append(Finding("misestimate", n["id"],
                                 f"{label(n)} の行の数の見積もり {num(n['est_rows'])} に対し、実際は {num(n['rows'])}"
                                 f"（{misestimate(n):.0f}倍のずれ）。統計が古くないか（ANALYZE）を確かめます"))
        if n["type"] == "Nested Loop" and raw.get("Rows Removed by Join Filter", 0) >= 1_000_000:
            found.append(Finding("join-filter", n["id"],
                                 f"Nested Loop が {raw['Rows Removed by Join Filter']:,} 組を比べて捨てています"))
        if raw.get("Sort Space Type") == "Disk":
            found.append(Finding("sort-disk", n["id"],
                                 f"並べ替えがメモリに入らず、ディスクを {raw['Sort Space Used']:,} kB 使っています（work_mem）"))
    return sorted(found, key=lambda f: (f.node, ORDER.index(f.code)))


def descendants(ns, i):
    out, stack = [], [i]
    while stack:
        p = stack.pop()
        kids = [n for n in ns if n["parent"] == p]
        out += kids
        stack += [k["id"] for k in kids]
    return out


if __name__ == "__main__":
    import sys

    from plan import load
    for f in diagnose(load(sys.argv[1])):
        print(f"[{f.code}] 節 {f.node}：{f.message}")
