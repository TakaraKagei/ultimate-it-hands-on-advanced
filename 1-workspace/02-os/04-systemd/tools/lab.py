"""実験室（systemd が動くコンテナ）の中で動かす。山田さんの案と、自分のユニットを、同じ実験にかける。

    docker exec uitho-systemd python3 /work/tools/lab.py            # 両方
    docker exec uitho-systemd python3 /work/tools/lab.py mine       # 自分のだけ

自分のユニットは、先に（パソコンの側で）python 02-os/04-systemd/tools/make_units.py で作っておく。
"""

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

W = Path("/work")
ETC = Path("/etc/systemd/system")
DROP = ETC / "nightly.service.d"
SOURCES = {"yamada": W / "review" / "yamada_units", "mine": W / "out" / "units"}


def sh(*cmd, check=False):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(r.stderr)
    return r


def prop(unit, *names):
    out = sh("systemctl", "show", unit, "-p", ",".join(names)).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def reset():
    for u in ("nightly.timer", "nightly.service"):
        sh("systemctl", "disable", "--now", u)
    sh("systemctl", "reset-failed")
    shutil.rmtree(DROP, ignore_errors=True)
    for f in ("nightly.service", "nightly.timer"):
        (ETC / f).unlink(missing_ok=True)
    for p in ("/var/log/nightly.log", "/etc/uitho-nightly.conf", "/var/lib/uitho-alerts/alerts.log",
              "/var/lib/systemd/timers/stamp-nightly.timer"):
        Path(p).unlink(missing_ok=True)
    sh("systemctl", "daemon-reload")


def install(name):
    reset()
    for f in ("nightly.service", "nightly.timer"):
        shutil.copy(SOURCES[name] / f, ETC / f)
    shutil.copy(W / "tools" / "notify@.service", ETC / "notify@.service")
    Path("/etc/uitho").mkdir(exist_ok=True)
    secret = Path("/etc/uitho/db.secret")
    secret.write_text("cafe-pass-0000\n")
    secret.chmod(0o600)
    sh("systemctl", "daemon-reload", check=True)


def mode(m, timeout=None):
    DROP.mkdir(exist_ok=True)
    lines = ["[Service]", f"Environment=UITHO_MODE={m}"]
    if timeout:
        lines.append(f"TimeoutStartSec={timeout}")
    (DROP / "lab.conf").write_text("\n".join(lines) + "\n")
    sh("systemctl", "daemon-reload")
    sh("systemctl", "reset-failed", "nightly.service")


def run(m, wait=15, timeout=None):
    """モードを変えて 1 回動かし、終わる（か wait 秒たつ）まで待つ。"""
    mode(m, timeout)
    since = time.strftime("%Y-%m-%d %H:%M:%S")
    sh("systemctl", "start", "--no-block", "nightly.service")
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(0.5)
        st = prop("nightly.service", "ActiveState")["ActiveState"]
        if st in ("inactive", "failed") and time.time() - t0 > 1.5:
            break
    p = prop("nightly.service", "ActiveState", "Result", "NRestarts", "MemoryPeak", "ExecMainStatus")
    log = sh("journalctl", "-u", "nightly.service", "--since", since, "-o", "cat", "--no-pager").stdout
    if Path("/var/log/nightly.log").exists():
        log += Path("/var/log/nightly.log").read_text()
    sh("systemctl", "stop", "nightly.service")
    sh("systemctl", "reset-failed", "nightly.service")
    peak = p.get("MemoryPeak", "")
    return {"state": p["ActiveState"], "result": p["Result"], "restarts": int(p.get("NRestarts") or 0),
            "memory_peak_mb": round(int(peak) / 2**20) if peak.isdigit() else None,
            "starts": log.count("始めます"), "log": [x for x in log.splitlines() if x.startswith("nightly:")][-3:],
            "user": next((x.split("user=")[1].rstrip("）") for x in log.splitlines() if "user=" in x), None),
            "seconds": round(time.time() - t0, 1)}


def experiment(name):
    install(name)
    r = {}
    v = sh("systemd-analyze", "verify", str(ETC / "nightly.service"), str(ETC / "nightly.timer"))
    r["verify"] = [x for x in (v.stdout + v.stderr).splitlines() if x.strip() and "notify@" not in x]
    sec = sh("systemd-analyze", "security", "nightly.service", "--no-pager").stdout
    m = re.search(r"Overall exposure level for nightly.service: ([\d.]+) (\S+)", sec)
    r["exposure"] = [float(m.group(1)), m.group(2)] if m else None
    r["ok"] = run("ok")
    env = sh("runuser", "-u", "nobody", "--", "systemctl", "show", "nightly.service", "-p", "Environment").stdout.strip()
    r["secret_visible_to_others"] = "cafe-pass" in env
    r["fail"] = run("fail")
    alerts = Path("/var/lib/uitho-alerts/alerts.log")
    r["alerted"] = alerts.exists() and "nightly.service" in alerts.read_text()
    r["hog"] = run("hog")
    r["hang"] = run("hang", wait=10, timeout="5s")
    r["etc"] = run("etc")
    r["etc_written"] = Path("/etc/uitho-nightly.conf").exists()
    # Persistent=：前に動いたのが 2 日前だったことにして、タイマーを動かし直す
    shutil.rmtree(DROP, ignore_errors=True)
    sh("systemctl", "daemon-reload")
    stamp = Path("/var/lib/systemd/timers/stamp-nightly.timer")
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.touch()
    sh("touch", "-d", "2 days ago", str(stamp))
    Path("/var/log/nightly.log").unlink(missing_ok=True)
    since = time.strftime("%Y-%m-%d %H:%M:%S")
    sh("systemctl", "enable", "--now", "nightly.timer")
    time.sleep(4)
    log = sh("journalctl", "-u", "nightly.service", "--since", since, "-o", "cat", "--no-pager").stdout
    if Path("/var/log/nightly.log").exists():
        log += Path("/var/log/nightly.log").read_text()
    t = prop("nightly.timer", "NextElapseUSecRealtime", "LastTriggerUSec")
    nxt = t.get("NextElapseUSecRealtime", "")
    r["timer"] = {"next": nxt, "last": t.get("LastTriggerUSec")}
    # 逃した分は、すぐ（RandomizedDelaySec= があれば、その分だけ遅れて）動く
    r["catch_up_after_downtime"] = "始めます" in log or (bool(nxt) and "02:30:00" not in nxt)
    reset()
    return r


def show(name, r):
    def res(x):
        extra = f"、再起動 {x['restarts']} 回" if x["restarts"] else ""
        mem = f"、メモリ最大 {x['memory_peak_mb']} MB" if x["memory_peak_mb"] is not None else ""
        return f"{x['state']}（{x['result']}{extra}{mem}、{x['seconds']} 秒）"
    print(f"\n■ {'山田さんの案' if name == 'yamada' else '自分のユニット'}")
    print(f"  systemd-analyze verify：{'警告なし' if not r['verify'] else str(len(r['verify'])) + ' 件の警告'}")
    for x in r["verify"][:3]:
        print(f"    {x}")
    print(f"  systemd-analyze security：{r['exposure'][0]} {r['exposure'][1]}（0 が安全、10 が危ない）")
    print(f"  ふつうに動かす：{res(r['ok'])}　動かした利用者の番号：{r['ok']['user']}（0 は root）")
    print(f"  ほかの人がパスワードを見られる：{'はい' if r['secret_visible_to_others'] else 'いいえ'}")
    print(f"  失敗させる：{res(r['fail'])}　知らせが届いた：{'はい' if r['alerted'] else 'いいえ'}")
    print(f"  メモリを使いすぎる：{res(r['hog'])}")
    print(f"  終わらない（上限 5 秒にして試す）：{res(r['hang'])}")
    print(f"  /etc に書こうとする：{res(r['etc'])}　書けてしまった：{'はい' if r['etc_written'] else 'いいえ'}")
    print(f"  2 日止まっていたあとでタイマーを入れる：{'逃した分を 1 回だけ、すぐ動かす' if r['catch_up_after_downtime'] else '逃した分は動かない'}"
          f"（次に動く時刻：{r['timer']['next']}）")


if __name__ == "__main__":
    names = sys.argv[1:] or ["yamada", "mine"]
    results = {}
    for n in names:
        if not (SOURCES[n] / "nightly.service").exists():
            print(f"{SOURCES[n]} にユニットがありません。先に make_units.py を動かしてください")
            continue
        results[n] = experiment(n)
        show(n, results[n])
    (W / "out").mkdir(exist_ok=True)
    (W / "out" / "lab.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
