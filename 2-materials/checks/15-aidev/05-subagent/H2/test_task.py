"""A01-AIDEV-005-H2 のチェック内容。"""

import re

from helpers import TARGET, load

ROOT = TARGET / "fixtures" / "logs"
REAL = {"file": "07-payments.log", "line": 1326, "time": "2026-12-26T14:00:12", "level": "ERROR",
        "text": "db pool exhausted size=20 waiting=57"}


def test_1_行を確かめる():
    c = load("crosscheck")
    assert c.verify(REAL, ROOT) == ("ok", 1326)
    assert c.verify({**REAL, "line": 1300}, ROOT) == ("wrong-line", 1326)
    assert c.verify({**REAL, "text": "network outage detected"}, ROOT) == ("not-found", None)
    assert c.verify({**REAL, "file": "../../../etc/passwd"}, ROOT)[0] == "not-found"
    assert c.verify({**REAL, "file": "99-none.log"}, ROOT)[0] == "not-found"


def test_2_採用と却下():
    c = load("crosscheck")
    fake = {**REAL, "line": 1330, "time": "2026-12-26T13:58:40", "text": "network outage detected between payments and db"}
    ok, bad = c.crosscheck([REAL, {**REAL, "line": 5}, fake], ROOT)
    assert len(ok) == 2 and ok[1]["line"] == 1326 and ok[1]["fixed_from"] == 5
    assert len(bad) == 1 and bad[0]["reason"]


def test_3_時刻の順と区切り():
    c = load("crosscheck")
    a = {**REAL}
    b = {**REAL, "file": "10-notify.log", "time": "2026-12-26T13:35:00"}
    d = {**REAL, "level": "INFO", "time": "2026-12-26T13:00:00"}
    assert c.timeline([a, b, d]) == [b, a]
    assert c.timeline([a, b, d], "2026-12-26T13:50:00") == [a]


def test_4_やり直す仕事():
    c = load("crosscheck")
    tasks = [{"id": "t1", "files": ["07-payments.log", "02-auth.log"]}, {"id": "t2", "files": ["06-checkout.log"]}]
    assert c.redo_ids(tasks, [{"file": "07-payments.log"}]) == ["t1"]
    assert c.redo_ids(tasks, []) == []


def _front(text):
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    assert m, "最初と最後を --- で囲んだ設定（frontmatter）がありません"
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    return meta, m.group(2)


def test_5_Subagentの定義():
    p = TARGET / "agents" / "log-investigator.md"
    assert p.exists(), "agents/log-investigator.md がありません"
    meta, body = _front(p.read_text(encoding="utf-8"))
    assert meta.get("name") == "log-investigator"
    assert 10 <= len(meta.get("description", "")) <= 120, "description は、いつ使うかが分かる長さに"
    tools = {t.strip() for t in meta.get("tools", "").split(",") if t.strip()}
    assert tools, "tools を書いて、道具をしぼってください（書かないと、使える道具をすべて受けつぎます）"
    assert tools <= {"Read", "Grep", "Glob"}, f"調べる係に要らない道具があります：{tools - {'Read', 'Grep', 'Glob'}}"
    assert "行番号" in body, "報告に、ファイル名と行番号を付けるように書いてください"
