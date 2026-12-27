"""A01-OS-004-H2 模範解答：ユニットファイルを読み、危ない書き方を見つけ、守りを固めたユニットを作る。"""

import re

UNITS = {"": 1, "B": 1, "K": 1024, "M": 1024**2, "G": 1024**3, "T": 1024**4}
SPANS = {"us": 1e-6, "ms": 1e-3, "s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "hr": 3600, "d": 86400}
SECRET = re.compile(r"PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY", re.I)


def parse(text):
    """{セクション: [(キー, 値), ...]}。コメント（# と ;）・行の終わりの \\ のつなぎに対応する。"""
    out, section, buf = {}, None, ""
    for raw in text.splitlines():
        line = buf + raw.strip()
        if line.endswith("\\"):
            buf = line[:-1].rstrip() + " "
            continue
        buf = ""
        if not line or line[0] in "#;":
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            out.setdefault(section, [])
        elif "=" in line and section is not None:
            k, v = line.split("=", 1)
            out[section].append((k.strip(), v.strip()))
    return out


def values(unit, section, key):
    """そのキーの値を、書かれた順に。空の代入（Key=）は、それまでの値を消す。"""
    vals = []
    for k, v in unit.get(section, []):
        if k == key:
            vals = [] if v == "" else vals + [v]
    return vals


def value(unit, section, key, default=None):
    vals = values(unit, section, key)
    return vals[-1] if vals else default


def to_bytes(text):
    """'200M' → 209715200（1024 倍ずつ）。'infinity' は None。"""
    text = text.strip()
    if text == "infinity":
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([KMGT]?)B?", text)
    if not m:
        raise ValueError(text)
    return int(float(m.group(1)) * UNITS[m.group(2)])


def to_seconds(text):
    """'5min 30s' → 330。数だけなら秒。'infinity' は None。"""
    text = text.strip()
    if text == "infinity":
        return None
    total = 0.0
    for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]*)", text):
        total += float(num) * SPANS[unit or "s"]
    return total


def _yes(v):
    return (v or "").lower() in ("yes", "true", "1", "on")


def audit(service_text, timer_text=None):
    """見つけた問題のコードを、決まった順に並べて返す。"""
    s = parse(service_text)
    t = parse(timer_text) if timer_text else None
    found = []
    user = value(s, "Service", "User")
    if (user in (None, "root", "0")) and not _yes(value(s, "Service", "DynamicUser")):
        found.append("runs-as-root")
    if t is not None and value(s, "Service", "Type", "simple") != "oneshot":
        found.append("batch-not-oneshot")
    if value(s, "Service", "Restart", "no") in ("always", "on-success"):
        found.append("restart-loop")
    if any(SECRET.search(v.split("=", 1)[0]) for e in values(s, "Service", "Environment") for v in e.split()):
        found.append("secret-in-environment")
    if value(s, "Service", "MemoryMax") in (None, "infinity"):
        found.append("no-memory-limit")
    timeouts = [value(s, "Service", k) for k in ("TimeoutStartSec", "RuntimeMaxSec", "TimeoutSec")]
    if all(x in (None, "infinity") for x in timeouts):
        found.append("no-timeout")
    if value(s, "Service", "ProtectSystem") != "strict":
        found.append("writable-system")
    if not _yes(value(s, "Service", "PrivateTmp")):
        found.append("no-private-tmp")
    if not _yes(value(s, "Service", "NoNewPrivileges")):
        found.append("no-new-privileges")
    out = value(s, "Service", "StandardOutput", "journal")
    if out.startswith(("append:", "file:", "truncate:")):
        found.append("log-to-file")
    if not values(s, "Unit", "OnFailure"):
        found.append("silent-failure")
    if t is not None:
        if values(s, "Install", "WantedBy"):
            found.append("service-installed")
        if not _yes(value(t, "Timer", "Persistent")):
            found.append("not-persistent")
    return found


def render(spec):
    """spec の辞書から、(service の文字列, timer の文字列) を作る。"""
    unit = [
        "[Unit]",
        f"Description={spec['description']}",
        f"OnFailure={spec.get('on_failure', 'notify@%n.service')}",
        "",
        "[Service]",
        "Type=oneshot",
        f"User={spec['user']}",
        f"ExecStart={spec['exec']}",
    ]
    for k, v in spec.get("environment", {}).items():
        unit.append(f"Environment={k}={v}")
    for name, path in spec.get("credentials", {}).items():
        unit.append(f"LoadCredential={name}:{path}")
    if spec.get("state_dir"):
        unit.append(f"StateDirectory={spec['state_dir']}")
    unit += [
        f"MemoryMax={spec.get('memory_max', '200M')}",
        f"CPUQuota={spec.get('cpu_quota', '50%')}",
        f"TimeoutStartSec={spec.get('timeout', '30min')}",
        "ProtectSystem=strict",
        "ProtectHome=yes",
        "PrivateTmp=yes",
        "PrivateDevices=yes",
        "NoNewPrivileges=yes",
        "ProtectKernelTunables=yes",
        "ProtectKernelModules=yes",
        "ProtectControlGroups=yes",
        "ProtectKernelLogs=yes",
        "ProtectClock=yes",
        "ProtectHostname=yes",
        "ProtectProc=invisible",
        "ProcSubset=pid",
        "RestrictSUIDSGID=yes",
        "RestrictRealtime=yes",
        "RestrictNamespaces=yes",
        "RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX",
        "LockPersonality=yes",
        "MemoryDenyWriteExecute=yes",
        "CapabilityBoundingSet=",
        "SystemCallArchitectures=native",
        "SystemCallFilter=@system-service",
        "UMask=0077",
        "",
    ]
    timer = [
        "[Unit]",
        f"Description={spec['description']} (timer)",
        "",
        "[Timer]",
        f"OnCalendar={spec['calendar']}",
        "Persistent=true",
        f"RandomizedDelaySec={spec.get('randomized_delay', '0')}",
        "",
        "[Install]",
        "WantedBy=timers.target",
        "",
    ]
    return "\n".join(unit), "\n".join(timer)
