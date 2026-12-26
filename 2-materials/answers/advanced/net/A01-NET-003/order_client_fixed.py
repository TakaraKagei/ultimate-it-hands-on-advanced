"""review/order_client.py を直したもの（A01-NET-003-R1 の模範解答）。

サーバーの証明書を、店の CA で確かめる（名前も確かめる）。端末の証明書も出す（mTLS）。
"""

import socket
import sys

from mtls import client_context


def main(port="8443", store="store-001"):
    ctx = client_context("certs/ca.crt", f"certs/{store}.crt", f"certs/{store}.key")
    with socket.create_connection(("127.0.0.1", int(port))) as raw:
        with ctx.wrap_socket(raw, server_hostname="orders.shop.test") as s:
            s.sendall(b"order store=store-001 item=101 qty=2\n")
            print("返事：", s.recv(4096).decode().strip(), f"（{s.version()}）")


if __name__ == "__main__":
    main(*sys.argv[1:])
