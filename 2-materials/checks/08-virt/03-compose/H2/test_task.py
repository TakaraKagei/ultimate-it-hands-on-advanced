"""A01-VIRT-003-H2 のチェック内容。H1 の compose_merge.py で重ねた結果を使う。"""

import yaml

from helpers import TARGET, load

S = TARGET / "stack"


def ld(name):
    return yaml.safe_load((S / name).read_text(encoding="utf-8"))


def stacks():
    m = load("compose_merge")
    dev = m.effective([ld("compose.yaml"), ld("compose.override.yaml")], m.parse_env((S / "env.dev").read_text()))
    prod = m.effective([ld("compose.yaml"), ld("compose.prod.yaml")],
                       {**m.parse_env((S / "env.prod").read_text()), "DB_PASSWORD": "from-secret-store"}, ["tools"])
    return dev["services"], prod["services"]


def test_1_順番():
    c = load("compose_plan")
    dev, prod = stacks()
    assert c.order(dev) == [["cache", "db"], ["api", "worker"]]
    assert c.order(prod) == [["cache", "db"], ["api", "migrate"], ["worker"]]
    try:
        c.order({"a": {"depends_on": ["b"]}, "b": {"depends_on": ["c"]}, "c": {"depends_on": ["a"]}, "d": {}})
    except ValueError as e:
        assert "a" in str(e) and "d" not in str(e)
    else:
        raise AssertionError("輪は ValueError")


def test_2_台数():
    c = load("compose_plan")
    dev, prod = stacks()
    assert c.replicas(prod["api"]) == 3 and c.replicas(dev["api"]) == 1 and c.replicas(dev["api"], 4) == 4
    assert c.container_names("komorebi", "api", 3) == ["komorebi-api-1", "komorebi-api-2", "komorebi-api-3"]


def test_3_ポートの衝突():
    c = load("compose_plan")
    dev, prod = stacks()
    assert c.port_conflicts(dev) == []
    assert c.port_conflicts(prod) == ["api: 3台で 8000 を取り合う", "api: 3台で 9100 を取り合う"]
    assert c.port_conflicts(dev, {"api": 2}) == ["api: 2台で 8000 を取り合う", "api: 2台で 5678 を取り合う"]
    svc = {"api": {"ports": ["8000:80"]}, "web": {"ports": ["8000:8080", "9000"]}, "x": {"ports": ["127.0.0.1:8000:1"]}}
    assert c.port_conflicts(svc) == ["api と web: 0.0.0.0:8000/tcp"], "IP が違えば別。ホストのポートがないものは衝突しない"


def test_4_起動の時刻():
    c = load("compose_plan")
    dev, prod = stacks()
    t = c.start_times(prod, {"db": 1.07}, {"migrate": 3.0})
    assert t == {"cache": 0.0, "db": 0.0, "api": 1.07, "migrate": 1.07, "worker": 4.07}
    assert c.start_times(dev, {"db": 1.07}, {})["worker"] == 1.07, "migrate がなければ待たない"


def test_5_docker_run():
    c = load("compose_plan")
    dev, prod = stacks()
    assert c.docker_run("komorebi", "db", dev["db"]) == [
        "docker", "run", "-d", "--name", "komorebi-db-1", "--network", "komorebi_default", "--network-alias", "db",
        "-e", "POSTGRES_PASSWORD=dev-practice", "--health-cmd", "pg_isready -U postgres", "--health-interval", "5s",
        "-v", "komorebi_dbdata:/var/lib/postgresql", "postgres:18"]
    r = c.docker_run("komorebi", "api", prod["api"], 2)
    assert r[4] == "komorebi-api-2" and r[-4:] == ["komorebi/api:1.4.2", "python", "-O", "/app/server.py"]
    assert r[r.index("-e") + 1] == "APP_MODE=prod"
    assert "--health-cmd" not in r
    v = c.docker_run("p", "api", dev["api"])
    assert v[v.index("-v") + 1] == "./app:/app", "パスのボリュームは名前を付けない"
