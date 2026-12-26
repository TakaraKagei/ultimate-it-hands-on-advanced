"""練習用の「にせのサーバー」。同じ名前の証明書を、自分で自分に署名して名のる（攻撃のまね）。

    python3 tools/fake_server.py 8443

受け取った注文を、そのまま画面に出す（盗み見のまね）。
"""

import socket
import ssl
import sys


def main(port="8443"):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("certs/fake.crt", "certs/fake.key")
    srv = socket.create_server(("127.0.0.1", int(port)))
    print(f"にせのサーバー :{port}", flush=True)
    while True:
        raw, _ = srv.accept()
        try:
            with ctx.wrap_socket(raw, server_side=True) as conn:
                print(f"盗み見：{conn.recv(4096)!r}", flush=True)
                conn.sendall(b"OK\n")
        except (ssl.SSLError, OSError) as e:
            print(f"相手が握手をやめた：{getattr(e, 'reason', e)}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
