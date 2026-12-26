"""A01-VIRT-003-H2 の模範解答：重ねた設定から、起動の順番・台数・ポートの衝突・docker run の命令を作る。"""

from compose_merge import deps, port_key


def order(services):
    """起動の段（同時に起動してよいサービスのまとまり）のリスト。各段は名前の順。
    services にない依存先は数えない。輪になっていたら ValueError（輪のサービスの名前を入れる）。"""
    need = {n: {d for d in deps(s) if d in services} for n, s in services.items()}
    done, levels = set(), []
    while len(done) < len(need):
        lv = sorted(n for n, d in need.items() if n not in done and d <= done)
        if not lv:
            raise ValueError("依存が輪になっています: " + ", ".join(sorted(set(need) - done)))
        levels.append(lv)
        done |= set(lv)
    return levels


def replicas(svc, scale=None):
    """台数。scale（--scale のつもり）があればそれ、なければ deploy.replicas、なければ 1。"""
    if scale is not None:
        return scale
    return int((svc.get("deploy") or {}).get("replicas", 1))


def container_names(project, name, n):
    return [f"{project}-{name}-{i}" for i in range(1, n + 1)]


def port_conflicts(services, scale=None):
    """衝突のリスト（文字列）。
    - 2台以上のサービスが、決まったホストのポートを公開している："api: 3台で 8000 を取り合う"
    - 別のサービスが、同じホストの IP とポートを使う："api と web: 0.0.0.0:8000"
    ホストのポートがない（"8000" だけ）ものは衝突しない。並びは見つけた順（サービスの名前の順）。"""
    scale = scale or {}
    out, used = [], {}
    for n in sorted(services):
        s = services[n]
        k = replicas(s, scale.get(n))
        for p in s.get("ports", []):
            ip, pub, _, proto = port_key(p)
            if not pub:
                continue
            if k > 1:
                out.append(f"{n}: {k}台で {pub} を取り合う")
            where = f"{ip or '0.0.0.0'}:{pub}/{proto}"
            if where in used and used[where] != n:
                out.append(f"{used[where]} と {n}: {where}")
            used.setdefault(where, n)
    return out


def start_times(services, ready, finish):
    """各サービスが起動する時刻 {名前: 秒}。依存のない サービスは 0。
    service_started は依存先の起動の時刻、service_healthy はそれに ready[依存先]、
    service_completed_successfully は finish[依存先] を足した時刻を待つ。いちばん遅いものに合わせる。"""
    t = {}
    for lv in order(services):
        for n in lv:
            w = 0.0
            for d, o in deps(services[n]).items():
                if d not in services:
                    continue
                c = o["condition"]
                extra = ready.get(d, 0) if c == "service_healthy" else finish.get(d, 0) if c == "service_completed_successfully" else 0
                w = max(w, t[d] + extra)
            t[n] = round(w, 3)
    return t


def _health_cmd(test):
    if isinstance(test, str):
        return test
    if test[0] == "CMD-SHELL":
        return test[1]
    if test[0] == "CMD":
        return " ".join(test[1:])
    raise ValueError(f"分からない healthcheck.test: {test}")


def docker_run(project, name, svc, index=1):
    """1台ぶんの docker run の引数のリスト。
    順番：docker run -d --name 名前 --network プロジェクト_default --network-alias サービス名
          -e K=V（名前の順）・--health-cmd・--health-interval・-p・-v（名前つきボリュームは プロジェクト_名前）・イメージ・command"""
    cmd = ["docker", "run", "-d", "--name", f"{project}-{name}-{index}", "--network", f"{project}_default",
           "--network-alias", name]
    for k, v in sorted((svc.get("environment") or {}).items()):
        cmd += ["-e", k if v is None else f"{k}={v}"]
    hc = svc.get("healthcheck")
    if hc:
        cmd += ["--health-cmd", _health_cmd(hc["test"])]
        if "interval" in hc:
            cmd += ["--health-interval", hc["interval"]]
    for p in svc.get("ports", []):
        cmd += ["-p", str(p)]
    for v in svc.get("volumes", []):
        src, _, rest = str(v).partition(":")
        if not src.startswith((".", "/", "~")):
            src = f"{project}_{src}"
        cmd += ["-v", f"{src}:{rest}"]
    cmd.append(svc["image"])
    cmd += list(svc.get("command") or [])
    return cmd
