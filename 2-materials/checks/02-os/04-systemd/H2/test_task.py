"""A01-OS-004-H2 のチェック内容。"""

from helpers import TARGET, load

YAMADA = (TARGET / "review" / "yamada_units")


def test_1_ユニットファイルを読む():
    u = load("unitfile")
    text = """# コメント
[Unit]
Description=x
; これもコメント
[Service]
ExecStart=/bin/a \\
  --long
Environment=A=1
Environment=
Environment=B=2
"""
    unit = u.parse(text)
    assert u.value(unit, "Unit", "Description") == "x"
    assert u.value(unit, "Service", "ExecStart") == "/bin/a --long"
    assert u.values(unit, "Service", "Environment") == ["B=2"], "空の代入は、それまでの値を消す"
    assert u.value(unit, "Service", "User", "root") == "root"


def test_2_大きさと時間():
    u = load("unitfile")
    assert u.to_bytes("200M") == 200 * 1024 * 1024 and u.to_bytes("1G") == 1024**3 and u.to_bytes("512") == 512
    assert u.to_bytes("infinity") is None
    assert u.to_seconds("5min 30s") == 330 and u.to_seconds("90") == 90 and u.to_seconds("1h") == 3600
    assert u.to_seconds("infinity") is None


def test_3_山田さんの案の問題():
    u = load("unitfile")
    found = u.audit((YAMADA / "nightly.service").read_text(), (YAMADA / "nightly.timer").read_text())
    assert found == ["runs-as-root", "batch-not-oneshot", "restart-loop", "secret-in-environment", "no-memory-limit",
                     "no-timeout", "writable-system", "no-private-tmp", "no-new-privileges", "log-to-file",
                     "silent-failure", "service-installed", "not-persistent"], found
    ok = """[Unit]
OnFailure=notify@%n.service
[Service]
Type=oneshot
DynamicUser=yes
MemoryMax=100M
RuntimeMaxSec=10min
ProtectSystem=strict
PrivateTmp=yes
NoNewPrivileges=yes
Environment=MODE=fast
"""
    assert u.audit(ok) == []
    assert u.audit(ok.replace("MemoryMax=100M", "MemoryMax=infinity")) == ["no-memory-limit"]
    assert u.audit(ok.replace("MODE=fast", "MODE=fast API_TOKEN=abc")) == ["secret-in-environment"]


def test_4_守りを固めたユニットを作る():
    u = load("unitfile")
    spec = {"description": "Nightly", "user": "batch", "exec": "/usr/bin/python3 /work/jobs/nightly.py",
            "calendar": "*-*-* 02:30:00", "credentials": {"db": "/etc/uitho/db.secret"}, "state_dir": "uitho",
            "memory_max": "200M", "timeout": "30min", "randomized_delay": "10min"}
    service, timer = u.render(spec)
    assert u.audit(service, timer) == []
    s, t = u.parse(service), u.parse(timer)
    assert u.value(s, "Service", "LoadCredential") == "db:/etc/uitho/db.secret"
    assert "cafe" not in service and u.value(s, "Service", "StateDirectory") == "uitho"
    assert u.to_bytes(u.value(s, "Service", "MemoryMax")) == 200 * 1024 * 1024
    assert u.value(t, "Timer", "OnCalendar") == "*-*-* 02:30:00" and u.value(t, "Timer", "Persistent") == "true"
    assert u.value(t, "Install", "WantedBy") == "timers.target" and not u.values(s, "Install", "WantedBy")
