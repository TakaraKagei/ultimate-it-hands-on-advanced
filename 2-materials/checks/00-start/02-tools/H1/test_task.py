"""A01-START-002-H1 のチェック内容。"""

from helpers import load


def test_1_バージョンの数字を読み取る():
    m = load("env_check")
    cases = {
        "Python 3.14.6": (3, 14, 6),
        "git version 2.54.0": (2, 54, 0),
        "Docker version 29.10.2, build 57d3ebd50e": (29, 10, 2),
        "Apple clang version 17.0.0 (clang-1700.6.4.2)": (17, 0, 0),
        "gcc (Debian 14.2.0-19) 14.2.0": (14, 2, 0),
        "jq-1.7": (1, 7),
    }
    for text, want in cases.items():
        got = m.parse_version(text)
        assert got == want, f"parse_version({text!r}) は {want} のはずですが、{got!r} でした"


def test_2_読み取れないときはNone():
    m = load("env_check")
    got = m.parse_version("command not found")
    assert got is None, f"数字がない文では None を返すはずですが、{got!r} でした"


def test_3_そろっていれば問題なし():
    m = load("env_check")
    found = {"python3": "Python 3.14.6", "git": "git version 2.54.0"}
    got = m.check(found, {"python3": (3, 14), "git": (2, 40)})
    assert got == [], f"必要なバージョン以上なら、問題のリストは空のはずですが、{got!r} でした"


def test_4_ない道具と古い道具を見つける():
    m = load("env_check")
    found = {"python3": "Python 3.12.1", "git": "git version 2.54.0", "docker": None}
    got = m.check(found, {"python3": (3, 14), "git": (2, 40), "docker": (24, 0)})
    assert len(got) == 2, f"問題は2つ（python3 が古い・docker がない）のはずですが、{got!r} でした"
    joined = "\n".join(got)
    assert "python3" in joined and "docker" in joined, f"問題の文に、道具の名前を入れよう：{got!r}"
    assert "git" not in joined, "git は足りているので、問題に入れないはずです"


def test_5_バージョンは数として比べる():
    m = load("env_check")
    got = m.check({"git": "git version 2.9.0"}, {"git": (2, 40)})
    assert len(got) == 1, "2.9 は 2.40 より古いはずです（文字として比べると、逆になってしまいます）"
    got = m.check({"git": "git version 2.100.1"}, {"git": (2, 40)})
    assert got == [], "2.100 は 2.40 より新しいはずです"
