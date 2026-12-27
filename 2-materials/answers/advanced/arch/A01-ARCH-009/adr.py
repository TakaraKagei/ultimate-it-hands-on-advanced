"""A01-ARCH-009-H2 模範解答：ADR（設計の判断の記録）を読み、足りないところを見つける。"""

import re
from pathlib import Path

SECTIONS = ("背景", "検討した案", "決定", "結果")
STATUSES = ("提案", "承認", "却下", "置きかえ済み")


def parse(text):
    """{"number", "title", "status", "supersedes", "sections": {見出し: 本文}}。"""
    m = re.search(r"^# ADR-(\d+)：(.+)$", text, re.M)
    adr = {"number": int(m.group(1)) if m else None, "title": m.group(2).strip() if m else None,
           "status": None, "supersedes": None, "sections": {}}
    s = re.search(r"^- 状態：(.+)$", text, re.M)
    if s:
        adr["status"] = s.group(1).strip()
    r = re.search(r"^- 置きかえ：ADR-(\d+)", text, re.M)
    if r:
        adr["supersedes"] = int(r.group(1))
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        adr["sections"][name.strip()] = body.strip()
    return adr


def bullets(body):
    return [ln[2:].strip() for ln in body.splitlines() if ln.startswith("- ")]


def lint(adr):
    """1 つの ADR の問題の一覧。"""
    p = []
    if adr["number"] is None:
        p.append("見出しが「# ADR-番号：題名」になっていない")
    for s in SECTIONS:
        if s not in adr["sections"]:
            p.append(f"「{s}」がない")
    if adr["status"] not in STATUSES:
        p.append(f"状態「{adr['status']}」は {'・'.join(STATUSES)} のどれでもない")
    opts = bullets(adr["sections"].get("検討した案", ""))
    if "検討した案" in adr["sections"] and len(opts) < 2:
        p.append("検討した案が 2 つ未満")
    res = bullets(adr["sections"].get("結果", ""))
    if "結果" in adr["sections"]:
        if not any(b.startswith("良い") for b in res):
            p.append("結果に「良い」がない")
        if not any(b.startswith("悪い") for b in res):
            p.append("結果に「悪い」がない")
    return p


def lint_all(folder):
    """フォルダの中の ADR 全部。{ファイル名: [問題]}（問題のないファイルは入れない）。置きかえの食い違いも見る。"""
    files = sorted(Path(folder).glob("*.md"))
    adrs = {f.name: parse(f.read_text(encoding="utf-8")) for f in files}
    probs = {name: lint(a) for name, a in adrs.items()}
    by_no = {}
    for name, a in adrs.items():
        if a["number"] in by_no:
            probs[name].append(f"番号 {a['number']} が {by_no[a['number']]} と重なっている")
        by_no.setdefault(a["number"], name)
    replaced = {a["supersedes"]: name for name, a in adrs.items() if a["supersedes"] is not None}
    for no, who in replaced.items():
        if no not in by_no:
            probs[who].append(f"置きかえる ADR-{no:04d} がない")
        elif adrs[by_no[no]]["status"] != "置きかえ済み":
            probs[by_no[no]].append(f"{who} に置きかえられたのに、状態が「置きかえ済み」でない")
    for name, a in adrs.items():
        if a["status"] == "置きかえ済み" and a["number"] not in replaced:
            probs[name].append("「置きかえ済み」なのに、置きかえた ADR がない")
    return {n: p for n, p in probs.items() if p}


def index(folder):
    """ADR の一覧表（Markdown）。"""
    rows = ["| 番号 | 題名 | 状態 |", "|---|---|---|"]
    for f in sorted(Path(folder).glob("*.md")):
        a = parse(f.read_text(encoding="utf-8"))
        rows.append(f"| ADR-{a['number']:04d} | {a['title']} | {a['status']} |")
    return "\n".join(rows)
