"""後輩の山田さんが書いた、店の端末から注文を送るプログラム（A01-NET-003-R1 で調べる対象）。

山田さんの報告：「最初は『証明書を確かめられない』というエラーが出ました。
確かめる設定を外したら、つながるようになりました。TLS で暗号にしているので、安全です」

    python3 review/order_client.py 8443
"""

import socket
import ssl
import sys


def main(port="8443"):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False             # エラーが出たので外した
    ctx.verify_mode = ssl.CERT_NONE        # エラーが出たので外した
    with socket.create_connection(("127.0.0.1", int(port))) as raw:
        with ctx.wrap_socket(raw, server_hostname="orders.shop.test") as s:
            s.sendall(b"order store=store-001 item=101 qty=2 card=4111-xxxx-xxxx-1111\n")
            print("返事：", s.recv(4096).decode().strip(), f"（{s.version()}）")


if __name__ == "__main__":
    main(*sys.argv[1:])
