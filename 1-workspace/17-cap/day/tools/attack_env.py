"""攻めてみる練習の場を作る（127.0.0.1・一時フォルダ）。注文 2 人分・レシート・隣に置いた練習用の設定ファイル。"""

import json
import tempfile
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path

L = Path(__file__).resolve().parent.parent


@contextmanager
def attack_env(make_members_server):
    from app.store import Store
    users = json.loads((L / "fixtures" / "users.json").read_text(encoding="utf-8"))
    tk = list(users)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        st = Store(d / "day.db")
        st.seed("limited-blend", 100)
        rec = d / "receipts"
        rec.mkdir()
        (d / "config.json").write_text(json.dumps({"api_key": "practice-key-not-real"}), encoding="utf-8")
        for t in (tk[0], tk[0], tk[1]):
            o = st.place_order(users[t], uuid.uuid4().hex, "limited-blend", 1)[1]
            (rec / f"{o['id']}.txt").write_text(f"レシート {o['id']} 限定ブレンド 1 袋\n", encoding="utf-8")
        srv = make_members_server(st, d / "members.db", users, rec)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            yield {"port": srv.server_address[1], "token_a": tk[0], "token_b": tk[1],
                   "user_a": users[tk[0]], "user_b": users[tk[1]], "sku": "limited-blend",
                   "store": st, "members_db": d / "members.db", "receipts": rec}
        finally:
            srv.shutdown()
            srv.server_close()
