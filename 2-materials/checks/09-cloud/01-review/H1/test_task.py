"""A01-CLOUD-001-H1 のチェック内容。fixtures/arch.yaml（山田さんの案）を使う。"""

import yaml

from helpers import TARGET, load


def arch():
    return yaml.safe_load((TARGET / "fixtures" / "arch.yaml").read_text(encoding="utf-8"))


def close(a, b, tol=1e-6):
    return abs(a - b) < tol


def test_1_基本():
    m = load("availability")
    assert close(m.serial(0.9999, 0.9999, 0.9999), 0.99970003)
    assert close(m.parallel(0.999, 0.999), 0.999999)
    assert close(m.from_mtbf(4, 2), 2 / 3)
    assert m.downtime_minutes(0.999) == 43.2 and m.downtime_minutes(0.9999, days=365) == 52.6
    assert m.nines(0.999) == 3 and m.nines(0.9995) == 3 and m.nines(0.99) == 2


def test_2_ゾーン():
    m = load("availability")
    same = {"availability": 0.995, "replicas": 2, "zones": ["a", "a"]}
    split = {"availability": 0.995, "replicas": 2, "zones": ["a", "b"]}
    one = {"availability": 0.999, "replicas": 1, "zones": ["a"]}
    ext = {"availability": 0.999, "replicas": 1, "zones": ["external"]}
    assert close(m.component(same, 0.9995), 0.9995 * (1 - 0.005 ** 2))
    assert close(m.component(split, 0.9995), 1 - (1 - 0.9995 * 0.995) ** 2)
    assert close(m.component(one, 0.9995), 0.9995 * 0.999)
    assert close(m.component(ext, 0.9995), 0.999), "external はゾーンの故障を受けない"
    assert m.component(split, 0.9995) > m.component(same, 0.9995)


def test_3_全体():
    m = load("availability")
    a = m.system(arch())
    assert close(a, 0.99528427, 1e-7)
    assert m.downtime_minutes(a) == 203.7 and m.nines(a) == 2


def test_4_弱いところ():
    m = load("availability")
    assert m.spof(arch()) == ["app", "cache", "db"], "台が2つでも、同じゾーンなら1つの場所で止まる"
    up = m.best_upgrade(arch())
    assert [n for n, _ in up] == ["cache", "db", "app"]
    assert close(up[0][1], 0.99677670, 1e-7)
