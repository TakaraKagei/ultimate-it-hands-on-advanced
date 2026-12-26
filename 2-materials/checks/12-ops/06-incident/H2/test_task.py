"""A01-OPS-006-H2 のチェック内容。"""

import json

from helpers import TARGET, load

FIX = TARGET / "fixtures"


def test_1_時系列():
    p, i = load("postmortem"), load("incident")
    assert p.clock(0) == "14:02" and p.clock(58) == "15:00" and p.clock(75) == "15:17"
    tl = p.timeline(i.load(FIX / "events_B.jsonl"))
    assert tl[0].startswith("14:07 alert") and tl[4] == "14:19 change 14:02 の設定の変更を元に戻す"
    assert not any(" chat " in x or " observe " in x for x in tl) and len(tl) == 11


def test_2_責める言い方():
    p = load("postmortem")
    text = (TARGET / "review" / "yamada_postmortem.md").read_text(encoding="utf-8")
    assert [n for n, _ in p.blame_lines(text)] == [5, 6, 7]
    assert p.blame_lines("14:19 に設定を戻した。\n確認の手順がなかった。") == []


def test_3_やることを確かめる():
    p = load("postmortem")
    acts = json.loads((FIX / "actions_draft.json").read_text(encoding="utf-8"))
    got = {a["id"]: p.check_action(a) for a in acts}
    assert got[1] == ["担当がない", "期限がない", "種類がない", "あいまい"]
    assert got[4] == ["あいまい", "人を変えようとしている"] and got[6] == ["期限がない", "あいまい"]
    assert [k for k, v in got.items() if not v] == [2, 3, 5, 7]


def test_4_振り返りのきっかけ():
    p, i = load("postmortem"), load("incident")
    ev, me = i.load(FIX / "events_A.jsonl"), i.load(FIX / "metrics_A.jsonl")
    kt = i.key_times(ev, me)
    assert p.triggers(kt, i.impact(me), ev) == ["利用者に見える障害", "当番が戻す作業をした", "解決に時間がかかった"]
    assert p.triggers({"detect": None, "mitigate": 3, "resolve": 10}, {"failed": 10}, []) == ["監視で気づけなかった"]
