"""A01-OPS-006-H2 模範解答：責めない振り返りのための、確かめる道具。"""

import re

BLAME = ["不注意", "のせい", "悪かった", "勝手に", "ミス", "怠", "徹底させる"]
VAGUE = ["気をつける", "注意する", "徹底", "速くする", "がんばる", "意識する"]
KINDS = {"prevent", "detect", "mitigate"}


def clock(t_min, start="14:02"):
    h, m = map(int, start.split(":"))
    h2, m2 = divmod(h * 60 + m + t_min, 60)
    return f"{h2}:{m2:02d}"


def timeline(events, kinds=("alert", "ack", "declare", "change", "escalate", "handoff", "update", "resolve")):
    """振り返りの時系列：["14:07 alert 決済の…", …]（chat などは除く）"""
    return [f"{clock(e['t_min'])} {e['kind']} {e['text']}" for e in events if e["kind"] in kinds]


def blame_lines(text):
    """人を責める言い方を含む行 → [(行番号, 見つけた言葉)]"""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for w in BLAME:
            if w in line:
                out.append((i, w))
                break
    return out


def check_action(item):
    """やることの 1 つを確かめる → 足りないところのリスト（空なら良い）"""
    probs = []
    if not item.get("owner"):
        probs.append("担当がない")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item.get("due") or ""):
        probs.append("期限がない")
    if item.get("kind") not in KINDS:
        probs.append("種類がない")
    if any(w in item["text"] for w in VAGUE):
        probs.append("あいまい")
    if re.search(r"(さん|君)に", item["text"]):
        probs.append("人を変えようとしている")
    return probs


def triggers(times, impact, events, user_visible_min=5, resolve_min=30):
    """振り返りを書くきっかけのうち、当てはまるもの。"""
    out = []
    if times["mitigate"] is not None and times["mitigate"] >= user_visible_min and impact["failed"] > 0:
        out.append("利用者に見える障害")
    if any(e["kind"] == "change" and e.get("action") == "rollback" for e in events):
        out.append("当番が戻す作業をした")
    if times["resolve"] is not None and times["resolve"] >= resolve_min:
        out.append("解決に時間がかかった")
    if times["detect"] is None:
        out.append("監視で気づけなかった")
    return out
