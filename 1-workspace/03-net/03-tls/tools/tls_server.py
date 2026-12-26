"""練習用の、TLS の注文の API。

    python3 tools/tls_server.py 8443            # ふつうの TLS（だれでもつながる）
    python3 tools/tls_server.py 8443 --mtls     # 端末の証明書を求め、mtls.py（A01-NET-003-H2）で確かめる
    python3 tools/tls_server.py 8443 --tls12    # TLS 1.2 までにする（くらべるため）

1行の注文を受け取り、1行の返事を返す。
"""

import socket
import ssl
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # 学習者の mtls.py（このレッスンのフォルダ）を読めるように


def handle(conn, mtls):
    try:
        with conn:
            who = "-"
            line = conn.recv(4096)
            if mtls:
                import mtls as M
                ok, reason = M.authorize(conn.getpeercert(), {"store-001", "store-002", "store-003"})
                who = reason
                if not ok:
                    conn.sendall(f"拒否：{reason}\n".encode())
                    print(f"拒否 {reason}", flush=True)
                    return
            print(f"受け取り {conn.version()} {who} {line[:60]!r}", flush=True)
            conn.sendall(b"OK " + line[:40] + b"\n")
    except (ssl.SSLError, OSError) as e:
        print(f"失敗 {type(e).__name__} {e}", flush=True)


def main(port="8443", *opts):
    if "--mtls" in opts:
        import mtls as M
        ctx = M.server_context("certs/server.crt", "certs/server.key", "certs/ca.crt")
    else:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain("certs/server.crt", "certs/server.key")
    if "--tls12" in opts:
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    srv = socket.create_server(("127.0.0.1", int(port)))
    print(f"待ち受け中 :{port} {' '.join(opts)}", flush=True)
    while True:
        raw, _ = srv.accept()
        try:
            conn = ctx.wrap_socket(raw, server_side=True)
        except (ssl.SSLError, OSError) as e:
            print(f"握手の失敗 {type(e).__name__} {getattr(e, 'verify_message', None) or getattr(e, 'reason', e)}", flush=True)
            raw.close()
            continue
        threading.Thread(target=handle, args=(conn, "--mtls" in opts), daemon=True).start()


if __name__ == "__main__":
    main(*sys.argv[1:])
