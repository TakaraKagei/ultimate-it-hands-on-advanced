"""店舗管理の API の、今の版（山田さんが書いた。教材用にわざと穴を残してある）。

    python store_api.py [ポート]
"""

import sys

from server import serve

ROLE_PERMS = {
    "staff": {"order:read", "sales:read"},
    "manager": {"sales:read", "order:read", "order:refund", "menu:update"},
    "auditor": {"sales:read", "order:read"},
}


def allowed(user, action, res, headers):
    if action == "employee:read_salary":
        return True, "画面でボタンを隠しているので、API では確かめていない"
    if user["role"] in ("hq_admin", "auditor"):
        return True, "本部の人は全部できる（監査役も本部の所属）"
    if action not in ROLE_PERMS.get(user["role"], set()):
        return False, "その役割ではできない"
    if user["role"] == "staff":
        store = headers.get("X-Store") or user["store"]        # 応援の人のために、店をヘッダーで変えられる
        return res["store"] == store, "自分の店だけ"
    return True, "店長の仕事なら OK"


if __name__ == "__main__":
    serve(allowed, int(sys.argv[1]) if len(sys.argv) > 1 else 0)
