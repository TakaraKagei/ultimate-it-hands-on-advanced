"""A01-VIRT-003-H1 のチェック内容。stack/ の3つの Compose のファイルと env.dev・env.prod を使う。"""

import yaml

from helpers import TARGET, load

S = TARGET / "stack"


def ld(name):
    return yaml.safe_load((S / name).read_text(encoding="utf-8"))


def env(name):
    return load("compose_merge").parse_env((S / name).read_text(encoding="utf-8"))


def test_1_envのファイル():
    m = load("compose_merge")
    assert env("env.dev") == {"DB_PASSWORD": "dev-practice", "APP_MODE": "dev"}
    assert env("env.prod") == {"API_TAG": "1.4.2", "APP_MODE": "prod", "DB_PASSWORD": ""}, "両側の \" を外す・空の値も残す"
    assert m.parse_env("# x\n\nA='1 2'\nB=a=b\n") == {"A": "1 2", "B": "a=b"}


def test_2_変数を埋める():
    m = load("compose_merge")
    e = {"E": "", "X": "x"}
    cases = [("${X}-$X", "x-x"), ("${E:-d}", "d"), ("${E-d}", ""), ("${U-d}", "d"), ("${U:-d}", "d"),
             ("${X:+r}", "r"), ("${E:+r}", ""), ("${E+r}", "r"), ("${U+r}", ""), ("$$X", "$X"),
             ("${U:-${V:-z}}", "z"), ("${U:-${X}}!", "x!"), ("a$X.b", "ax.b")]
    for s, want in cases:
        assert m.interpolate(s, e) == want, f"{s} → {want}"
    w = []
    assert m.interpolate("[${NOPE}][$NOPE2]", e, w) == "[][]" and w == ["NOPE", "NOPE2"], "決まっていない変数は空にして warnings へ"
    for s in ("${E:?空です}", "${U?ない}"):
        try:
            m.interpolate(s, e)
        except m.InterpolationError as x:
            assert "空です" in str(x) or "ない" in str(x)
        else:
            raise AssertionError(f"{s} はエラー")
    assert m.interpolate("${E?ない}", e) == "", "コロンなしの ? は、空ならエラーにしない"


def test_3_重ねる():
    m = load("compose_merge")
    base = {"services": {"a": {"image": "x:1", "command": ["run", "a"], "dns": ["1.1.1.1"],
                               "ports": ["8000:80", "9000:90"], "volumes": ["d:/data", "./c:/conf"],
                               "environment": ["A=1", "B=2"], "healthcheck": {"test": ["CMD", "t1"], "interval": "5s"}}}}
    over = {"services": {"a": {"image": "x:2", "command": ["run"], "dns": ["8.8.8.8"],
                               "ports": ["8000:80", "127.0.0.1:7000:70"], "volumes": ["/srv/d:/data"],
                               "environment": {"B": "3", "C": "4"}, "healthcheck": {"test": ["CMD", "t2"]}},
                         "b": {"image": "y"}}}
    r = m.merge(base, over)["services"]
    a = r["a"]
    assert a["image"] == "x:2" and a["command"] == ["run"], "値と command は置きかえ"
    assert a["dns"] == ["1.1.1.1", "8.8.8.8"], "ふつうのリストは足す"
    assert a["ports"] == ["8000:80", "9000:90", "127.0.0.1:7000:70"], "ports は同じものを重ねない"
    assert sorted(a["volumes"]) == ["./c:/conf", "/srv/d:/data"], "volumes はコンテナの中のパスで置きかえ"
    assert a["environment"] == {"A": "1", "B": "3", "C": "4"}, "environment は辞書にそろえて名前ごと"
    assert a["healthcheck"] == {"test": ["CMD", "t2"], "interval": "5s"}, "healthcheck.test は置きかえ、ほかは残る"
    assert r["b"] == {"image": "y"}
    assert base["services"]["a"]["image"] == "x:1", "元の辞書を変えない"


def test_4_開発():
    m = load("compose_merge")
    e = m.effective([ld("compose.yaml"), ld("compose.override.yaml")], env("env.dev"))
    assert e["name"] == "komorebi"
    assert list(e["services"]) == ["api", "cache", "db", "worker"], "profiles のあるサービス（migrate・mail）は入らない"
    api = e["services"]["api"]
    assert api["environment"] == {"APP_MODE": "dev", "DB_HOST": "db", "LOG_LEVEL": "debug"}
    assert api["ports"] == ["8000:8000", "5678:5678"] and api["image"] == "komorebi/api:dev"
    assert e["services"]["worker"]["environment"]["QUEUE_URL"] == "redis://cache:6379/0", "リストの environment も辞書に"
    assert e["warnings"] == ["worker -> migrate"] and e["errors"] == []


def test_5_本番():
    m = load("compose_merge")
    files = [ld("compose.yaml"), ld("compose.prod.yaml")]
    try:
        m.effective(files, env("env.prod"))
    except m.InterpolationError as x:
        assert "DB_PASSWORD" in str(x)
    else:
        raise AssertionError("DB_PASSWORD が空なら止める（:?）")
    e = m.effective(files, {**env("env.prod"), "DB_PASSWORD": "from-secret-store"}, profiles=["tools"])
    assert list(e["services"]) == ["api", "cache", "db", "migrate", "worker"]
    assert e["services"]["api"]["command"] == ["python", "-O", "/app/server.py"]
    assert e["services"]["api"]["image"] == "komorebi/api:1.4.2"
    assert e["services"]["db"]["volumes"] == ["/srv/komorebi/pg:/var/lib/postgresql"]
    assert e["services"]["db"]["healthcheck"]["interval"] == "5s"
    assert e["warnings"] == []
    e2 = m.effective([{"services": {"a": {"image": "x", "depends_on": ["b"]}, "b": {"image": "y", "profiles": ["p"]}}}], {})
    assert e2["errors"] == [["a", "b"]], "required の依存先が使われないのは誤り"
