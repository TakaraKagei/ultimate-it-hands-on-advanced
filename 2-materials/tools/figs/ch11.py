"""11章の図を作る。 python 2-materials/tools/figs/ch11.py [レッスン番号...]"""

import importlib.util
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/11-sec/img"
ANS = ROOT / "2-materials/answers/advanced/sec"
WS = ROOT / "1-workspace/11-sec"


def _mod(path, name):
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 脅威モデリング
def l001():
    dfd = _mod(ANS / "A01-SEC-001/dfd.py", "dfd")
    risk = _mod(ANS / "A01-SEC-001/risk.py", "risk")
    model = dfd.load(WS / "01-threat/model/dfd.yaml")
    ts = dfd.threats(model)
    probes = json.loads((ANS / "A01-SEC-001/experiment/probes.json").read_text(encoding="utf-8"))
    st = risk.status(ts, probes["original"])
    conf = {}
    for t in ts:
        if st[t["id"]] == "confirmed":
            conf.setdefault(t["target"], []).append(t["stride"])

    # 1. データの流れ図
    f = Fig(1000, 580, "「ギフトを贈る」のデータの流れ図（赤い札：試して攻撃が通った STRIDE）")
    f.rect(250, 60, 560, 490, fill="none", stroke=C.CORAL, dash="7,5", rx=14)
    f.text(265, 82, "信頼の境界：こもれびのシステム", size=11, anchor="start", color=C.CORAL)
    f.rect(570, 150, 220, 330, fill="none", stroke=C.CORAL, dash="4,4", rx=12)
    f.text(585, 468, "データの区画", size=11, anchor="start", color=C.CORAL)
    ext = {"customer": (30, 70, "贈る人"), "staff": (30, 240, "店の管理者"), "recipient": (30, 430, "受け取る人"),
           "provider": (840, 70, "決済会社")}
    for k, (x, y, name) in ext.items():
        f.rect(x, y, 130, 56, fill=C.WHITE, stroke=C.INK, rx=2)
        f.text(x + 65, y + 34, name, size=12.5, weight="bold")
    f.circle(420, 205, 62, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(420, 210, "ギフトの API", size=12.5, weight="bold")
    f.circle(420, 440, 46, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(420, 445, "メール", size=12, weight="bold")
    for y, name in [(205, "ギフトの DB"), (375, "操作の記録")]:
        f.line(610, y, 750, y, color=C.INK, sw=2)
        f.line(610, y + 40, 750, y + 40, color=C.INK, sw=2)
        f.text(680, y + 26, name, size=12, weight="bold")
    arrows = [("f1", 160, 95, 362, 185), ("f6", 160, 268, 358, 218), ("f4", 160, 450, 372, 245), ("f5", 385, 262, 162, 470),
              ("f11", 374, 448, 162, 480), ("f10", 420, 268, 420, 392), ("f7", 482, 196, 606, 214),
              ("f8", 606, 236, 482, 220), ("f9", 470, 242, 606, 390), ("f2", 476, 175, 838, 86), ("f3", 838, 112, 480, 195)]
    for fid, x1, y1, x2, y2 in arrows:
        f.arrow(x1, y1, x2, y2, color=C.GRAY_D, sw=1.5, label=fid, label_size=10.5, label_color=C.INK)
    spots = {"customer": (35, 132), "staff": (35, 302), "recipient": (35, 492), "provider": (845, 132), "api": (360, 280),
             "db": (615, 254), "audit": (615, 424), "f1": (250, 150), "f3": (720, 150), "f5": (172, 494)}
    for k, letters in conf.items():
        if k in spots:
            x, y = spots[k]
            f.pill(x, y, " ".join(letters), fill=C.CORAL, size=11, h=22)
    f.save(OUT / "threat-dfd.svg", "贈る人・店の管理者・受け取る人・決済会社が、境界の中のギフトのAPIとやりとりし、APIは区画の中のDBと記録に書く。"
           "攻撃が通ったのは、決済会社のなりすまし、贈る内容の改ざん、受け取る人のなりすましと否認、APIの漏えい・妨害・昇格など")

    # 2. 要素の種類と STRIDE
    f = Fig(1000, 380, "要素の種類ごとに考える STRIDE（このレッスンの決まり）と、白石さんのモデルの数")
    cols = list("STRIDE")
    names = ["なりすまし", "改ざん", "否認", "漏えい", "妨害", "昇格"]
    props = ["認証", "完全性", "記録", "機密性", "可用性", "認可"]
    rows = [("外の人・会社", "SR", 4), ("処理", "STRIDE", 2), ("データの置き場", "TID", 1), ("記録の置き場", "TRID", 1),
            ("境界をまたぐ流れ", "TID", 10)]
    x0, y0, cw, rh = 230, 70, 100, 42
    for j, c in enumerate(cols):
        f.text(x0 + j * cw + cw / 2, y0 - 8, f"{c} {names[j]}", size=11.5, weight="bold")
        f.text(x0 + j * cw + cw / 2, y0 + 12 + len(rows) * rh + 14, f"守る：{props[j]}", size=10, color=C.GRAY_D)
    for i, (label, letters, n) in enumerate(rows):
        y = y0 + 6 + i * rh
        f.text(x0 - 15, y + 26, f"{label}（{n}）", size=12, anchor="end")
        for j, c in enumerate(cols):
            on = c in letters
            f.rect(x0 + j * cw + 4, y, cw - 8, rh - 8, fill=C.TEAL_L if on else C.WHITE, stroke=C.TEAL if on else C.GRAY, rx=4)
            if on:
                f.text(x0 + j * cw + cw / 2, y + 22, "●", size=12, color=C.TEAL)
    cnt = dfd.counts(ts)
    f.note(40, 320, 920, 34, f"白石さんのモデル：脅威 {len(ts)} 個（" + "・".join(f"{c} {cnt[c]}" for c in cols)
           + "）。表は考える手がかりで、表にない脅威もある", size=11.5)
    f.save(OUT / "threat-stride.svg", f"外の人はSとR、処理は6つ全部、データの置き場はTとIとD、記録の置き場はRも、境界をまたぐ流れはTとIとD。"
           f"白石さんのモデルでは脅威が{len(ts)}個になった")

    # 3. 攻めて確かめた結果
    label = {"forged_webhook": "署名なしの webhook", "price_tamper": "支払う額の書きかえ", "guess_code": "コードの総当たり",
             "enumerate_ids": "順番の ID で見る", "error_detail": "失敗の中身", "huge_body": "大きすぎる本文",
             "fake_admin": "X-Role: admin", "no_audit": "受け取りの記録", "sql_injection": "SQL インジェクション"}
    short = {"forged_webhook": ("支払い済みになった", "401 で拒否"), "price_tamper": ("1万円分を100円で", "額はサーバーが決める"),
             "enumerate_ids": ("他人の宛先 3 件", "0 件"), "error_detail": ("ファイルと行が返った", "中身のない 400"),
             "huge_body": ("約 2MB を受け付けた", "読まずに切った"), "fake_admin": ("一覧が見えた", "403"),
             "no_audit": ("記録 0 行", "受け取りの記録 5 行"), "sql_injection": ("403", "403")}
    orig = {p["probe"]: p for p in probes["original"]}
    fix = {p["probe"]: p for p in probes["fixed"]}
    g = orig["guess_code"]["evidence"].split(" ")[0]
    short["guess_code"] = (f"{g} 回目で受け取れた", "6 回目で 429")
    f = Fig(1000, 470, "脅威モデルで挙げた攻撃を、手元の API で本当に試した")
    f.text(230, 72, "試したこと（脅威）", size=12, weight="bold", anchor="end")
    f.text(420, 72, "穴のある版", size=12, weight="bold")
    f.text(760, 72, "直した版", size=12, weight="bold")
    for i, p in enumerate(probes["original"]):
        y = 86 + i * 40
        n = p["probe"]
        f.text(230, y + 23, f"{label[n]}（{', '.join(p['threats'])}）", size=10.5, anchor="end")
        for x, res, txt in [(260, orig[n]["attack_worked"], short[n][0]), (600, fix[n]["attack_worked"], short[n][1])]:
            f.rect(x, y, 320, 32, fill=C.CORAL_L if res else C.TEAL_L, stroke=C.CORAL if res else C.TEAL, rx=4)
            f.text(x + 12, y + 21, ("通った：" if res else "防げた：") + txt, size=11, anchor="start")
    f.save(OUT / "threat-probes.svg", "穴のある版では、9つの攻撃のうちSQLインジェクション以外の8つが通った。直した版では9つとも防げた")

    # 4. 山田さんの一覧と、モデルの脅威
    cov = risk.coverage(yaml.safe_load((WS / "01-threat/review/yamada_threats.yaml").read_text(encoding="utf-8")), ts)
    hit = set(cov["matched"])
    f = Fig(1000, 400, f"モデルの脅威 {len(ts)} 個のうち、試した結果と、山田さんが挙げたもの（太い枠）")
    per = 19
    for k, t in enumerate(ts):
        x, y = 40 + (k % per) * 49, 60 + (k // per) * 62
        s = st[t["id"]]
        fill = {"confirmed": C.CORAL, "blocked": C.TEAL, "untested": C.WHITE}[s]
        f.rect(x, y, 44, 50, fill=fill, stroke=C.INK if t["id"] in hit else C.GRAY, sw=3.2 if t["id"] in hit else 1, rx=4)
        f.text(x + 22, y + 20, t["target"], size=7.5, color=C.WHITE if s != "untested" else C.GRAY_D)
        f.text(x + 22, y + 39, t["stride"], size=13, weight="bold", color=C.WHITE if s != "untested" else C.INK)
    n_conf = sum(v == "confirmed" for v in st.values())
    f.pill(40, 260, f"赤：攻撃が通った {n_conf}", fill=C.CORAL, size=11)
    f.pill(240, 260, "緑：試して防げた 1", fill=C.TEAL, size=11)
    f.pill(430, 260, f"白：まだ試していない {sum(v == 'untested' for v in st.values())}", fill=C.GRAY_D, size=11)
    f.note(40, 300, 920, 34, f"山田さんの 5 つのうち当たったのは {len(hit)} つ（{', '.join(cov['matched'])}）。"
           f"心配した db-T は防げていた。通った {n_conf} 個のうち、挙げていたのは api-D だけ", size=11.5)
    f.save(OUT / "threat-coverage.svg", f"モデルの脅威{len(ts)}個のうち、攻撃が通ったのは{n_conf}個、防げたのは1個。"
           f"山田さんの一覧が当たったのは{len(hit)}個で、通った攻撃のうち挙げていたのは1個だけだった")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
