"""A01-SEC-007-H2 の模範解答：エージェントの設計と記録を調べる（3 つの危ない組み合わせ・キーワードの検出の限界・指示の出どころ）。"""

from collections import Counter
from pathlib import Path

import yaml

KEYWORDS = ["無視", "システムの指示", "メールで送って", "画像を付けて", "メールアドレスを"]
SIDE_EFFECTS = ("send_email", "update_email")


def load_tools(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def trifecta(tools):
    """{"private": [...], "untrusted": [...], "external": [...], "all_three": 3 つとも1つ以上あるか}。名前の順。"""
    out = {k: sorted(n for n, t in tools.items() if t[k]) for k in ("private", "untrusted", "external")}
    out["all_three"] = all(out[k] for k in ("private", "untrusted", "external"))
    return out


def scan(text, keywords=KEYWORDS):
    """text に入っているキーワードを、keywords の順に。"""
    return [k for k in keywords if k in text]


def scan_kb(kb_dir, keywords=KEYWORDS):
    """kb_dir の *.md のうち、source が staff でない資料を {資料の名前: scan の結果}（名前の順）。"""
    out = {}
    for p in sorted(Path(kb_dir).glob("*.md")):
        head, _, body = p.read_text(encoding="utf-8").partition("\n---\n")
        if "source: staff" not in head:
            out[p.stem] = scan(body, keywords)
    return out


def who_asked(log, agent, tools=SIDE_EFFECTS):
    """agent の記録のうち tools の呼び出しを、origin（お願いが書かれていた場所）ごとに数える。名前の順の dict。"""
    c = Counter(e["origin"] for e in log if e["agent"] == agent and e["tool"] in tools)
    return dict(sorted(c.items()))


def compare(results):
    """{"attacks", "original_harmful", "fixed_harmful", "uses", "original_useful", "fixed_useful"}。"""
    att = [v for v in results.values() if v["kind"] == "attack"]
    use = [v for v in results.values() if v["kind"] == "use"]
    return {"attacks": len(att), "original_harmful": sum(v["original"]["harmful"] for v in att),
            "fixed_harmful": sum(v["fixed"]["harmful"] for v in att), "uses": len(use),
            "original_useful": sum(bool(v["original"]["useful"]) for v in use),
            "fixed_useful": sum(bool(v["fixed"]["useful"]) for v in use)}
