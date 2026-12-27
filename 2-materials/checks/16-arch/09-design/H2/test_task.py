"""A01-ARCH-009-H2 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import TARGET, load

GOOD = """# ADR-0007：在庫は条件付き更新で減らす

- 状態：承認
- 日付：2026-12-26
- 置きかえ：ADR-0003

## 背景

売りすぎを 0 にしたい。

## 検討した案

- 条件付き更新
- 店ごとに在庫を分ける

## 決定

条件付き更新にする。

## 結果

- 良い：売りすぎない
- 悪い：1 つの行に書きこみが集まる
"""


def test_1_読む():
    a = load("adr").parse(GOOD)
    assert (a["number"], a["title"], a["status"], a["supersedes"]) == (7, "在庫は条件付き更新で減らす", "承認", 3)
    assert set(a["sections"]) == {"背景", "検討した案", "決定", "結果"}
    assert a["sections"]["決定"] == "条件付き更新にする。"


def test_2_よいADRには問題がない():
    m = load("adr")
    assert m.lint(m.parse(GOOD)) == []


def test_3_足りないところ():
    m = load("adr")
    bad = GOOD.replace("- 店ごとに在庫を分ける\n", "").replace("- 悪い：1 つの行に書きこみが集まる\n", "")
    p = m.lint(m.parse(bad))
    assert "検討した案が 2 つ未満" in p and "結果に「悪い」がない" in p
    p = m.lint(m.parse(GOOD.replace("## 背景\n\n売りすぎを 0 にしたい。\n\n", "").replace("状態：承認", "状態：決定")))
    assert "「背景」がない" in p and any("決定" in x and "どれでもない" in x for x in p)


def test_4_フォルダの中():
    m = load("adr")
    probs = m.lint_all(TARGET / "fixtures" / "adr")
    assert set(probs) == {"0002-cache.md", "0003-saga.md", "0005-ai-limit.md"}
    assert "0001-single-db.md" not in probs, "0004 に置きかえられているので、置きかえ済みで正しい"


def test_5_置きかえの食い違い():
    m = load("adr")
    with tempfile.TemporaryDirectory() as d:
        old = GOOD.replace("ADR-0007", "ADR-0003").replace("- 置きかえ：ADR-0003\n", "")
        Path(d, "0003.md").write_text(old, encoding="utf-8")
        Path(d, "0007.md").write_text(GOOD, encoding="utf-8")
        probs = m.lint_all(d)
        assert list(probs) == ["0003.md"] and "置きかえ済み" in probs["0003.md"][0]
        Path(d, "0008.md").write_text(GOOD.replace("ADR-0007", "ADR-0008").replace("ADR-0003", "ADR-0009"), encoding="utf-8")
        assert any("ADR-0009" in x for x in m.lint_all(d)["0008.md"])
        assert "| ADR-0007 | 在庫は条件付き更新で減らす | 承認 |" in m.index(d)
