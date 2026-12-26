"""12-06 の障害対応の練習（作り物）。あなたが当番になって、決済の障害に対応する。

    python 12-ops/06-incident/tools/drill.py              # 自分で選んで進める（記録は out/my_events.jsonl と out/my_metrics.jsonl）
    python 12-ops/06-incident/tools/drill.py --team A     # 決まった進め方で再現して fixtures/ に書く（A と B）

設定：14:02 に決済の不正チェックの設定を変えた（新しい業者に切りかえ）。それから決済の約 35% が失敗している。
本当の原因は、新しい業者の窓口が時間切れになること。設定を元に戻すと止まる。
同じころ、毎日の集計で DB の CPU が高い（関係ない）。
時刻は 14:02 からの分。1 分に 300 件の決済が来る。
"""

import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parent.parent
PEOPLE = {"me": "あなた", "sato": "佐藤（決済）", "kato": "加藤（DB）", "tanaka": "田中（連絡）", "suzuki": "鈴木（SRE）"}

# 行動：名前 → (かかる分, 説明)
ACTIONS = {
    "ack": (1, "知らせを受けたと返す"),
    "declare": (2, "インシデントと宣言し、役割を決める（指揮：あなた、作業：佐藤、連絡：田中、記録：鈴木）"),
    "update": (2, "関係者に状況を知らせる"),
    "dashboard": (5, "ダッシュボードを見る"),
    "deploys": (3, "最近の変更の記録を見る"),
    "restart_db": (10, "DB を再起動する"),
    "scale_payment": (8, "決済のサーバーを増やす"),
    "rollback": (4, "14:02 の設定の変更を元に戻す"),
    "vendor": (5, "業者の担当チームを呼ぶ"),
    "observe": (5, "様子を見る"),
    "handoff": (2, "指揮を引き継ぐ（はっきり伝えて、返事をもらう）"),
    "resolve": (1, "解決したと宣言する"),
}

FINDINGS = {
    "dashboard": "決済の失敗は約 35%。DB の CPU は 85%（毎日の集計の時間）",
    "deploys": "14:02 に、決済の不正チェックの設定を変更（新しい業者に切りかえ）",
    "vendor": "新しい業者の窓口が、こちらの地域から時間切れになっている。業者が調査を始めた",
}


def clock(t_min):
    h, m = divmod(14 * 60 + 2 + t_min, 60)
    return f"{h}:{m:02d}"


class Sim:
    def __init__(self):
        self.t = 0
        self.events, self.metrics = [], []
        self.fail_rate = 0.35
        self.mitigated_at = None
        self.db_down_until = -1
        self.roles = {}
        self.alerted = False
        self.done = False
        self.tick(5)                     # 知らせが鳴るまでは、だれも気づいていない

    def log(self, who, kind, text, **kw):
        self.events.append({"t_min": self.t, "who": who, "kind": kind, "text": text, **kw})

    def tick(self, minutes):
        for _ in range(minutes):
            rate = 1.0 if self.t < self.db_down_until else self.fail_rate
            if self.mitigated_at is not None and self.t >= self.mitigated_at + 2:
                rate = 0.0 if self.t >= self.db_down_until else rate
            elif self.mitigated_at is not None and self.t >= self.mitigated_at:
                rate = min(rate, 0.05)
            self.metrics.append({"t_min": self.t, "requests": 300, "failed": round(300 * rate)})
            self.t += 1
            if not self.alerted and self.t >= 5:
                self.alerted = True
                self.log("monitor", "alert", "決済のエラーバジェットの消費が速い（1 時間で 14.4 倍を超えた）")

    def do(self, who, action, note=""):
        minutes, desc = ACTIONS[action]
        self.tick(minutes)
        if action == "declare":
            self.roles = {"ic": "me", "ops": "sato", "comms": "tanaka", "scribe": "suzuki"}
            self.log(who, "declare", desc, roles=self.roles)
        elif action == "update":
            text = note or "決済の一部が失敗しています。原因を調査中です。次は 15 分後に知らせます"
            if "{rb}" in text:
                text = text.replace("{rb}", clock(self.mitigated_at))
            self.log(who, "update", text)
        elif action in FINDINGS:
            self.log(who, "finding" if action != "vendor" else "escalate", FINDINGS[action], action=action)
        elif action == "restart_db":
            self.db_down_until = self.t + 2
            self.log(who, "change", desc, action=action)
        elif action in ("scale_payment", "rollback"):
            if action == "rollback" and self.mitigated_at is None:
                self.mitigated_at = self.t
            self.log(who, "change", desc, action=action)
        elif action == "handoff":
            self.roles = dict(self.roles, ic="suzuki")
            self.log(who, "handoff", note or "鈴木さん、今から指揮をお願いします。よろしいですか → 鈴木：引き受けました", to="suzuki")
        elif action == "resolve":
            self.done = True
            self.log(who, "resolve", desc)
        else:
            self.log(who, action, desc)

    def say(self, who, text):
        self.log(who, "chat", text)


SCRIPTS = {
    # A：指揮も役割もなく、みんなが思い思いに動く
    "A": [("observe", "me"), ("observe", "me"), ("ack", "me"), ("dashboard", "me"),
          ("chat", "kato", "DB の CPU が高い。DB が原因かも"), ("restart_db", "kato"),
          ("chat", "sato", "決済のサーバーが足りないのでは"), ("scale_payment", "sato"), ("dashboard", "me"),
          ("chat", "tanaka", "営業から問い合わせが来ています。今どうなっていますか？"), ("observe", "me"), ("deploys", "sato"),
          ("chat", "sato", "14:02 の設定変更が怪しい。原因を確かめてから戻したい"), ("vendor", "sato"), ("observe", "sato"),
          ("rollback", "sato"), ("resolve", "me"), ("update", "tanaka", "決済の障害は直りました")],
    # B：宣言して役割を分け、まず出血を止める
    "B": [("ack", "me"), ("declare", "me"), ("update", "tanaka"), ("deploys", "sato"),
          ("chat", "me", "14:02 の変更を戻します。強い反対はありますか？ → なし"), ("rollback", "sato"), ("observe", "sato"),
          ("update", "tanaka", "{rb} に設定を戻し、決済の失敗は止まりました。様子を見ています。次は 15 分後"),
          ("chat", "kato", "DB の CPU が高いが、毎日の集計なので関係なさそう。記録しておきます"), ("vendor", "sato"), ("observe", "sato"),
          ("handoff", "me"), ("update", "tanaka", "失敗は 0 のまま。原因は新しい業者の窓口の時間切れ。業者が調査中。次は 15 分後"),
          ("observe", "sato"), ("resolve", "suzuki"), ("update", "tanaka", "解決しました。振り返りを 3 日以内に共有します")],
}


def run_script(team):
    s = Sim()
    for step in SCRIPTS[team]:
        if step[0] == "chat":
            s.say(step[1], step[2])
        elif step[0] == "update" and len(step) > 2:
            s.do(step[1], "update", step[2])
        else:
            s.do(step[1], step[0])
    s.tick(10)                       # 解決のあと 10 分も記録する
    return s


def save(s, events_path, metrics_path):
    events_path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in s.events), encoding="utf-8")
    metrics_path.write_text("".join(json.dumps(m) + "\n" for m in s.metrics), encoding="utf-8")


def play():
    s = Sim()
    print(__doc__.split("\n\n")[2])
    while not s.done and s.t < 120:
        print(f"\n--- {clock(s.t)} ---")
        failed = s.metrics[-1]["failed"] if s.metrics else 105
        print(f"直近 1 分の決済の失敗：{failed} / 300 件")
        for k, (m, d) in ACTIONS.items():
            print(f"  {k:14s}（{m} 分）{d}")
        a = input("どうしますか？ > ").strip()
        if a not in ACTIONS:
            print("その行動はありません")
            continue
        note = input("知らせる内容 > ").strip() if a == "update" else ""
        s.do("me", a, note)
        for e in s.events[-3:]:
            if e["t_min"] >= s.t - ACTIONS[a][0]:
                print(f"  [{e['kind']}] {e['text']}")
    s.tick(10)
    out = L / "out"
    out.mkdir(exist_ok=True)
    save(s, out / "my_events.jsonl", out / "my_metrics.jsonl")
    print(f"\n記録しました：{out / 'my_events.jsonl'}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--team":
        team = sys.argv[2]
        sim = run_script(team)
        save(sim, L / "fixtures" / f"events_{team}.jsonl", L / "fixtures" / f"metrics_{team}.jsonl")
        print(f"チーム {team}：{len(sim.events)} 件の出来事、{sim.t} 分")
    else:
        play()
