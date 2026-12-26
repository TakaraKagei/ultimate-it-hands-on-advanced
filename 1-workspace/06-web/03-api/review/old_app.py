"""店のアプリ 1.x の、注文の部分（今も使われている）。"""

import json
import urllib.request

API = "https://api.shop.example/v1"


def show_order(order_id):
    with urllib.request.urlopen(f"{API}/orders/{order_id}") as r:
        order = json.loads(r.read())
    lines = []
    for item in order["items"]:
        lines.append(f"{item['name']} x{item['qty']}  {item['price'] * item['qty']}円")
    lines.append(f"合計 {order['total']}円")
    return "\n".join(lines)


def place_order(items):
    body = json.dumps({"items": items}).encode()
    req = urllib.request.Request(f"{API}/orders", data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        err = json.loads(e.read())
        return {"error": err["detail"]}
