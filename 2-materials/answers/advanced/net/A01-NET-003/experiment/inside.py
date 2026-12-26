"""コンテナの中で動かす実験（exp_tls.py から呼ぶ）。結果を JSON で標準出力に出す。"""

import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import time

WS = "/tmp/ws"
SOL = "/repo/2-materials/answers/advanced/net/A01-NET-003"
sys.path.insert(0, SOL)
import tlsparse as P  # noqa: E402


def sh(cmd):
    return subprocess.run(cmd, shell=True, cwd=WS, capture_output=True, text=True)


def start(args, log):
    p = subprocess.Popen([sys.executable, *args], cwd=WS, stdout=open(log, "w"), stderr=subprocess.STDOUT,
                         env=dict(os.environ, PYTHONPATH=WS))
    time.sleep(0.6)
    return p


def stop(p):
    p.kill()
    p.wait()


def ctx_client(maxv=None, cert=None):
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.load_verify_locations(f"{WS}/certs/ca.crt")
    c.set_alpn_protocols(["http/1.1"])
    if maxv:
        c.maximum_version = maxv
    if cert:
        c.load_cert_chain(f"{WS}/certs/{cert}.crt", f"{WS}/certs/{cert}.key")
    return c


def timed(ctx, port, session=None):
    t0 = time.perf_counter()
    raw = socket.create_connection(("127.0.0.1", port))
    raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # 小さな書き込みを待たせない
    t1 = time.perf_counter()
    s = ctx.wrap_socket(raw, server_hostname="orders.shop.test", session=session)
    t2 = time.perf_counter()
    s.sendall(b"order item=101\n")
    s.recv(4096)
    t3 = time.perf_counter()
    sess, reused = s.session, s.session_reused      # 相手が閉じる前に受け取る（閉じ方の不具合で、再開できなくなるのを避ける）
    s.close()
    return {"tcp": (t1 - t0) * 1000, "tls": (t2 - t1) * 1000, "total": (t3 - t0) * 1000, "reused": reused}, sess


def main():
    shutil.rmtree(WS, ignore_errors=True)
    shutil.copytree("/repo/1-workspace/03-net/03-tls", WS, ignore=shutil.ignore_patterns("certs", "out"))
    shutil.copy(f"{SOL}/mtls.py", WS)
    shutil.copy(f"{SOL}/order_client_fixed.py", WS)
    sh("sh tools/make_ca.sh")
    out = {}
    out["server_cert"] = sh("openssl x509 -in certs/server.crt -noout -dates -subject -ext subjectAltName").stdout
    # B. 握手のバイト列（遅延なし）
    caps = {}
    for name, opts, maxv in (("tls13", [], None), ("tls12", ["--tls12"], ssl.TLSVersion.TLSv1_2)):
        srv = start(["tools/tls_server.py", "8443", *opts], f"/tmp/srv_{name}.log")
        shutil.rmtree(f"{WS}/out", ignore_errors=True)
        tap = start(["tools/tap.py", "9443", "8443", "out/"], f"/tmp/tap_{name}.log")
        timed(ctx_client(maxv), 9443)
        time.sleep(0.3)
        c2s = open(f"{WS}/out/c2s-1.bin", "rb").read()
        s2c = open(f"{WS}/out/s2c-1.bin", "rb").read()
        caps[name] = {"c2s": c2s.hex(), "s2c": s2c.hex(), "summary": P.summary(c2s, s2c)}
        if name == "tls13":
            r = sh("curl -s --cacert certs/ca.crt --resolve orders.shop.test:9443:127.0.0.1 https://orders.shop.test:9443/ -m 3 -o /dev/null")
            time.sleep(0.3)
            c2 = open(f"{WS}/out/c2s-2.bin", "rb").read()
            s2 = open(f"{WS}/out/s2c-2.bin", "rb").read()
            caps["curl"] = {"summary": P.summary(c2, s2)}
        stop(tap)
        stop(srv)
    out["captures"] = caps
    # A. 時間（往復100ミリ秒）
    sh("tc qdisc add dev lo root netem delay 50ms")
    rows = {}
    for name, opts, maxv in (("tls12", ["--tls12"], ssl.TLSVersion.TLSv1_2), ("tls13", [], None)):
        srv = start(["tools/tls_server.py", "8443", *opts], f"/tmp/t_{name}.log")
        ctx = ctx_client(maxv)
        full = [timed(ctx, 8443)[0] for _ in range(3)]
        _, sess = timed(ctx, 8443)
        res = [timed(ctx, 8443, session=sess)[0] for _ in range(3)]
        rows[name] = {"full": min(full, key=lambda r: r["total"]), "resumed": min(res, key=lambda r: r["total"])}
        stop(srv)
    sh("tc qdisc del dev lo root")
    out["timing"] = rows
    # C. mTLS
    srv = start(["tools/tls_server.py", "8443", "--mtls"], "/tmp/mtls.log")
    res = {}
    for who in (None, "store-001", "store-002", "store-009", "rogue"):
        try:
            c = ctx_client(cert=who)
            raw = socket.create_connection(("127.0.0.1", 8443))
            with c.wrap_socket(raw, server_hostname="orders.shop.test") as s:
                s.sendall(b"order item=101\n")
                ans = s.recv(4096).decode().strip()
            res[str(who)] = {"client": ans}
        except (ssl.SSLError, OSError) as e:
            res[str(who)] = {"client": f"{type(e).__name__}: {getattr(e, 'reason', None) or e}"}
        time.sleep(0.2)
    stop(srv)
    log = open("/tmp/mtls.log").read().splitlines()
    out["mtls"] = {"results": res, "server_log": log}
    # D. にせのサーバー
    fake = start(["tools/fake_server.py", "8443"], "/tmp/fake.log")
    y = sh("python3 review/order_client.py 8443")
    f = sh("python3 order_client_fixed.py 8443")
    time.sleep(0.3)
    stop(fake)
    out["fake"] = {"yamada": (y.stdout + y.stderr).strip()[-300:], "fixed": (f.stdout + f.stderr).strip()[-300:],
                   "fake_log": open("/tmp/fake.log").read().splitlines()}
    real = start(["tools/tls_server.py", "8443"], "/tmp/real.log")
    y2 = sh("python3 review/order_client.py 8443")
    stop(real)
    real = start(["tools/tls_server.py", "8443", "--mtls"], "/tmp/real2.log")
    f2 = sh("python3 order_client_fixed.py 8443")
    stop(real)
    out["real"] = {"yamada": (y2.stdout + y2.stderr).strip()[-300:], "fixed": (f2.stdout + f2.stderr).strip()[-300:]}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
