"""09章の図を作る。 python 2-materials/tools/figs/ch09.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/09-cloud/img"
ANS = ROOT / "2-materials/answers/advanced/cloud"
WS = ROOT / "1-workspace/09-cloud"


def _mod(path, name):
    import importlib.util
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- 001 設計をレビューする
def l001():
    import yaml
    av = _mod(ANS / "A01-CLOUD-001/availability.py", "availability")
    arch = yaml.safe_load((WS / "01-review/fixtures/arch.yaml").read_text(encoding="utf-8"))

    # 1. 直列と並列・ゾーン
    f = Fig(980, 430, f"山田さんの案：直列にかけ算すると {av.system(arch) * 100:.2f}%（1か月で {av.downtime_minutes(av.system(arch)):g} 分止まる）")
    x = 30
    for n in arch["path"]:
        c = arch["components"][n]
        a = av.component(c, arch["zone_availability"])
        weak = n in av.spof(arch)
        f.rect(x, 90, 140, 150, fill=C.CORAL_L if weak else C.TEAL_L, stroke=C.CORAL if weak else C.TEAL)
        f.text(x + 70, 116, n, size=13, weight="bold", mono=True)
        for k, z in enumerate(c["zones"]):
            f.rect(x + 18 + k * 56, 132, 48, 40, fill=C.WHITE, stroke=C.GRAY_D)
            f.text(x + 42 + k * 56, 157, z if len(z) < 3 else z[:3], size=10, mono=True)
        f.text(x + 70, 196, f"{a * 100:.3f}%", size=11.5)
        f.text(x + 70, 222, "1つの場所で止まる" if weak else "", size=10, color=C.CORAL)
        if n != arch["path"][-1]:
            f.arrow(x + 142, 165, x + 160, 165)
        x += 160
    f.rect(30, 262, 920, 64, fill=C.MUSTARD_L, stroke=C.MUSTARD, rx=6)
    f.text(46, 286, "直列：どれか1つが止まると全体が止まる → かけ算。並列：全部止まったときだけ止まる → 1 −（止まる割合のかけ算）", size=11, anchor="start")
    f.text(46, 310, "ただし、同じゾーンの2台は、ゾーンが止まるといっしょに止まる", size=11, anchor="start")
    up = av.best_upgrade(arch)
    f.text(30, 360, "ゾーン b に1台足すと：" + "、".join(f"{n} → {a * 100:.3f}%" for n, a in up), size=11.5, anchor="start")
    f.text(30, 392, "3つともゾーンをまたいでも 99.88%。決済の会社（99.9%）を直列にしている限り、目標の 99.95% には届かない", size=11.5,
           anchor="start", color=C.CORAL)
    f.save(OUT / "review-avail.svg", "6つの部品を直列につないだ可用性。app・cache・dbはどれも1つのゾーンにあり、1つの場所で止まる部品として赤く示した")

    # 2. 実験：予想と測った値
    d = json.loads((ANS / "A01-CLOUD-001/experiment/chaos.json").read_text(encoding="utf-8"))
    sim = _mod(ANS / "A01-CLOUD-001/simulate.py", "simulate")
    p1, p2, T = d["plans"]["s1"], d["plans"]["s2"], d["T"]
    pred = [sim.predict([p1], T, "one"), sim.predict([p1, p2], T, "pick"), sim.predict([p1, p2], T, "any"),
            sim.predict([p1, p1], T, "any")]
    meas = [r["success"] for r in d["runs"]]
    names = ["1台", "2台・やり直さない", "2台・落ちた台を避ける", "2台・同じ予定で落ちる\n（同じゾーン）"]
    plt = mpl_setup()
    import numpy as np
    fig, ax = plt.subplots(figsize=(10, 3.2))
    xs = np.arange(4)
    ax.bar(xs - 0.18, [p * 100 for p in pred], 0.36, color=C.GRAY_D, label="予定からの予想")
    ax.bar(xs + 0.18, [m * 100 for m in meas], 0.36, color=[C.CORAL, C.CORAL, C.TEAL, C.CORAL], label="測った成功の割合")
    for i in range(4):
        ax.text(i - 0.18, pred[i] * 100 + 1, f"{pred[i] * 100:.1f}", ha="center", fontsize=8.5)
        ax.text(i + 0.18, meas[i] * 100 + 1, f"{meas[i] * 100:.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(xs, names)
    ax.set_ylim(0, 110)
    ax.set_ylabel("%", fontsize=9)
    ax.legend(fontsize=8.5, loc="upper left")
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "review-chaos.svg")

    # 3. 6つの柱
    f = Fig(980, 400, "Well-Architected の6つの柱で、設計を同じ順に問う")
    pillars = [("運用上の優秀性", "変更・障害に、手順と自動化で備えているか", C.WHITE),
               ("セキュリティ", "最小の権限・秘密の扱い・記録", C.CORAL_L),
               ("信頼性", "1つの場所で止まらないか・戻せるか", C.TEAL_L),
               ("パフォーマンス効率", "負荷に合わせて増減できるか", C.WHITE),
               ("コスト最適化", "使うぶんだけ払い、見張っているか", C.MUSTARD_L),
               ("持続可能性", "使わない資源を減らしているか", C.WHITE)]
    for i, (name, q, col) in enumerate(pillars):
        x = 30 + (i % 3) * 315
        y = 70 + (i // 3) * 150
        f.rect(x, y, 295, 130, fill=col, stroke=C.GRAY_D)
        f.text(x + 147, y + 40, name, size=14, weight="bold")
        f.text(x + 147, y + 80, q, size=11)
    f.text(490, 385, "柱ごとに「何が起きたら困るか」を問い、測れる数（可用性・RPO・費用）で答える", size=11, color=C.GRAY_D)
    f.save(OUT / "review-pillars.svg", "運用上の優秀性・セキュリティ・信頼性・パフォーマンス効率・コスト最適化・持続可能性の6つの柱と、それぞれで問うこと")


# ---------------------------------------------------------------- 002 IAMの判定を作る
def l002():
    d = json.loads((ANS / "A01-CLOUD-002/experiment/iam.json").read_text(encoding="utf-8"))

    # 1. 判定の順番
    f = Fig(980, 560, "IAM の判定：拒否を先に探し、許可は全部の関所で要る")
    steps = [("どこかに当てはまる Deny がある？", "明示的な拒否", C.CORAL_L),
             ("SCP の全部の段に Allow がある？", "暗黙の拒否（SCP）", C.MUSTARD_L),
             ("同じアカウントで、リソースポリシーが名指しで Allow？", None, C.TEAL_L),
             ("ID ベースの方針に Allow がある？", "暗黙の拒否（ID）", C.WHITE),
             ("境界があれば、境界にも Allow がある？", "暗黙の拒否（境界）", C.WHITE),
             ("別のアカウントなら、リソースポリシーにも Allow？", "暗黙の拒否（リソース）", C.WHITE)]
    y = 62
    for i, (q, no, col) in enumerate(steps):
        f.rect(40, y, 520, 52, fill=col, stroke=C.GRAY_D)
        f.text(300, y + 32, q, size=12.5)
        if i == 0:
            f.arrow(560, y + 26, 700, y + 26, label="ある")
            f.pill(710, y + 14, no, fill=C.CORAL)
        elif i == 2:
            f.arrow(560, y + 26, 700, y + 26, label="はい")
            f.pill(710, y + 14, "許可（境界・ID なしでも）", fill=C.TEAL)
        else:
            f.arrow(560, y + 26, 700, y + 26, label="いいえ")
            f.pill(710, y + 14, no, fill=C.GRAY_D)
        if i < len(steps) - 1:
            f.arrow(300, y + 52, 300, y + 72)
            f.text(312, y + 66, "ない" if i == 0 else ("いいえ" if i == 2 else "はい"), size=10, anchor="start", color=C.GRAY_D)
        y += 72
    f.arrow(300, y - 20, 300, y + 4)
    f.pill(270, y + 8, "許可", fill=C.TEAL, size=13)
    f.text(760, 530, f"自分の判定器と AWS のシミュレーター：{d['match']} / {d['total']} 通りで一致", size=11.5, color=C.GRAY_D)
    f.save(OUT / "iam-flow.svg", "IAMの判定の順番。明示的な拒否、SCPの全部の段、名指しのリソースポリシー、IDベースの方針、権限の境界、"
           "別のアカウントのリソースポリシーの順に確かめる")

    # 2. キーがないとき
    f = Fig(980, 400, "条件のキーが要求に「ない」とき、演算子ごとに結果が変わる")
    rows = [("StringEquals・Bool・IpAddress など", "偽", C.CORAL_L),
            ("StringNotEquals・NotIpAddress など（否定）", "真", C.TEAL_L),
            ("…IfExists", "真", C.TEAL_L),
            ("ForAllValues:…", "真", C.TEAL_L),
            ("ForAnyValue:…", "偽", C.CORAL_L),
            ("Null（\"true\" と書いた）", "真", C.TEAL_L)]
    for i, (op, r, col) in enumerate(rows):
        y = 64 + i * 44
        f.rect(40, y, 400, 36, fill=C.WHITE, stroke=C.GRAY_D)
        f.text(240, y + 23, op, size=12)
        f.rect(450, y, 70, 36, fill=col, stroke=C.GRAY_D)
        f.text(485, y + 23, r, size=13, weight="bold")
    f.rect(560, 64, 390, 256, fill=C.MUSTARD_L, stroke=C.MUSTARD)
    f.text(755, 92, "MFA なしでは消させない Deny（MFA のキーなし）", size=12, weight="bold")
    f.text(580, 128, "Bool false → 条件が偽 → Deny が効かない", size=12, anchor="start")
    f.text(580, 154, "→ 許可（AWS の判定も allowed）", size=12, anchor="start", color=C.CORAL)
    f.text(580, 196, "BoolIfExists false → キーがないので真", size=12, anchor="start")
    f.text(580, 222, "→ 明示的な拒否（explicitDeny）", size=12, anchor="start", color=C.TEAL)
    f.text(580, 264, "ForAllValues はタグのキーが1つもないと真", size=12, anchor="start")
    f.text(580, 290, "→「許したキーだけ」のつもりが、空で通る", size=12, anchor="start", color=C.CORAL)
    f.note(40, 340, 910, 40, "否定の演算子とIfExistsは「キーがないと真」。Deny に使うと効き、Allow に使うと広く許してしまう", size=11.5)
    f.save(OUT / "iam-missing.svg", "条件のキーがないときの結果の表。肯定の演算子・ForAnyValueは偽、否定の演算子・IfExists・ForAllValues・Nullは真")

    # 3. 権限の広さ
    f = Fig(980, 380, f"権限の広さ：見本の {d['actions']} 操作のうち、許してしまう数")
    items = [line.split()[0] for line in (WS / "02-iam/fixtures/actions.txt").read_text().splitlines() if line and not line.startswith("#")]
    danger = {"s3:DeleteBucket", "s3:PutBucketPolicy", "ec2:TerminateInstances", "dynamodb:DeleteTable", "rds:DeleteDBInstance",
              "kms:ScheduleKeyDeletion", "logs:DeleteLogGroup", "cloudtrail:StopLogging", "cloudtrail:DeleteTrail",
              "guardduty:DeleteDetector", "organizations:LeaveOrganization", "secretsmanager:GetSecretValue"}
    for row, (name, label) in enumerate([("app_role", "山田さんの案（NotAction iam:*）"), ("app_role_fixed", "直した案（使う操作だけ）")]):
        allowed = set(d["radius"][name])
        y = 80 + row * 130
        f.text(40, y - 12, f"{label}：{len(allowed)} 操作", size=13, weight="bold", anchor="start")
        for i, a in enumerate(items):
            x = 40 + i * 30
            ok = a in allowed
            col = (C.CORAL if a in danger else C.MUSTARD) if ok else C.WHITE
            f.rect(x, y, 26, 60, fill=col, stroke=C.GRAY_D, rx=4)
    f.rect(40, 330, 18, 18, fill=C.CORAL, stroke=C.GRAY_D, rx=3)
    f.text(64, 344, "許す：消す・記録を止める・秘密を読むなど、事故や攻撃で使われる操作", size=11, anchor="start")
    f.rect(560, 330, 18, 18, fill=C.MUSTARD, stroke=C.GRAY_D, rx=3)
    f.text(584, 344, "許す：ふつうの操作", size=11, anchor="start")
    f.rect(740, 330, 18, 18, fill=C.WHITE, stroke=C.GRAY_D, rx=3)
    f.text(764, 344, "許さない", size=11, anchor="start")
    f.save(OUT / "iam-radius.svg", f"見本の{d['actions']}操作のうち、山田さんの案は{len(d['radius']['app_role'])}操作を許し、"
           f"直した案は{len(d['radius']['app_role_fixed'])}操作だけを許す。山田さんの案は、記録を止める操作や消す操作も許している")


# ---------------------------------------------------------------- 003 守りを重ねる
def l003():
    d = json.loads((ANS / "A01-CLOUD-003/experiment/layers.json").read_text(encoding="utf-8"))

    # 1. 通り道
    f = Fig(980, 440, "守りの層：入るときも出るときも、ACL は毎回ルールを見る")
    boxes = [(40, "インターネット", C.WHITE), (220, "WAF\n（HTTP の中身）", C.MUSTARD_L), (400, "ネットワーク ACL\n（サブネットの境）", C.CORAL_L),
             (580, "セキュリティグループ\n（サーバーの前）", C.TEAL_L), (760, "サーバー", C.WHITE)]
    for x, label, col in boxes:
        f.rect(x, 70, 160, 90, fill=col, stroke=C.GRAY_D)
        for k, part in enumerate(label.split("\n")):
            f.text(x + 80, 108 + k * 24, part, size=12.5 if k == 0 else 11, weight="bold" if k == 0 else "normal")
    for x in (200, 380, 560, 740):
        f.arrow(x, 115, x + 20, 115)
    f.text(490, 190, "入るとき（要求）：WAF → ACL（入り）→ SG（入り）", size=12)
    f.rect(400, 220, 160, 70, fill=C.CORAL_L, stroke=C.CORAL)
    f.text(480, 250, "ACL（出）", size=12.5, weight="bold")
    f.text(480, 272, "ステートレス：毎回見る", size=10.5)
    f.rect(580, 220, 160, 70, fill=C.TEAL_L, stroke=C.TEAL)
    f.text(660, 250, "SG（出）", size=12.5, weight="bold")
    f.text(660, 272, "ステートフル：返事は通す", size=10.5)
    f.arrow(760, 255, 742, 255)
    f.arrow(578, 255, 562, 255)
    f.arrow(398, 255, 300, 255)
    f.text(250, 260, "返事", size=12)
    y = d["acl"]["nacl_yamada"]["reject_by_src"].get("10.0.1.10", 0)
    f.note(40, 320, 900, 90, "", size=11)
    f.text(56, 346, f"山田さんの ACL は、出ていくのを 80・443 番だけにした。返事の宛先は、相手の一時的なポート（1024〜65535 など）", size=11.5, anchor="start")
    f.text(56, 372, f"→ 記録したパケットのうち、サイトからの返事 {y} 個が拒否された。SG は返事を通しても、ACL で止まる", size=11.5, anchor="start", color=C.CORAL)
    f.text(56, 396, "WAF は HTTP の中身（パス・クエリ・送ってきた数）を見る。ACL・SG はアドレス・ポートしか見ない", size=11.5, anchor="start")
    f.save(OUT / "layers-path.svg", "要求はWAF、ネットワークACL、セキュリティグループの順に通る。返事はセキュリティグループでは自動で通るが、"
           "ネットワークACLでは毎回ルールを確かめるので、山田さんのACLでは返事が拒否された")

    # 2. 拒否の送り元
    plt = mpl_setup()
    import numpy as np
    srcs = ["10.0.1.10", "203.0.113.66"]
    labels = ["10.0.1.10（自分のサイトの返事）", "203.0.113.66（ポートを調べる人）"]
    yv = [d["acl"]["nacl_yamada"]["reject_by_src"].get(s, 0) for s in srcs]
    fv = [d["acl"]["nacl_fixed"]["reject_by_src"].get(s, 0) for s in srcs]
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ys = np.arange(2)
    ax.barh(ys + 0.2, yv, 0.38, color=C.CORAL, label="山田さんの ACL")
    ax.barh(ys - 0.2, fv, 0.38, color=C.TEAL, label="直した ACL")
    for i in range(2):
        ax.text(yv[i] + 10, i + 0.2, str(yv[i]), va="center", fontsize=9)
        ax.text(fv[i] + 10, i - 0.2, str(fv[i]), va="center", fontsize=9)
    ax.set_yticks(ys, labels)
    ax.invert_yaxis()
    ax.set_xlabel("拒否されたパケットの数", fontsize=9)
    ax.legend(fontsize=8.5, loc="lower right")
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "layers-reject.svg")

    # 3. WAF のレート
    http = sorted(json.loads((WS / "03-layers/fixtures/http_log.json").read_text(encoding="utf-8")), key=lambda q: q["t"])
    det = _mod(ANS / "A01-CLOUD-003/detect.py", "detect")
    rules = json.loads((WS / "03-layers/fixtures/rules.json").read_text(encoding="utf-8"))
    out = det.waf(http, rules["waf"])
    t0 = http[0]["t"]
    bf = [(q["t"] - t0, r) for q, r in zip(http, out) if q["ip"] == "192.0.2.99"]
    fig, ax = plt.subplots(figsize=(10, 3))
    xs = [t for t, _ in bf]
    cum = list(range(1, len(bf) + 1))
    cols = [C.TEAL if r["action"] == "Allow" else C.CORAL for _, r in bf]
    ax.scatter(xs, cum, c=cols, s=10)
    ax.axhline(20, color=C.GRAY_D, ls="--", lw=1)
    ax.text(xs[-1], 23, "上限 20 回／60 秒", ha="right", fontsize=9, color=C.GRAY_D)
    ax.set_xlabel("実験の始まりからの秒", fontsize=9)
    ax.set_ylabel("192.0.2.99 のログインの数", fontsize=9)
    ax.tick_params(labelsize=9)
    n_ok = sum(r["action"] == "Allow" for _, r in bf)
    ax.set_title(f"パスワードを試し続ける要求：{n_ok} 回通り、{len(bf) - n_ok} 回止まった（緑＝通過・赤＝ブロック）", fontsize=10)
    fig.tight_layout()
    mpl_save(fig, OUT / "layers-waf.svg")


# ---------------------------------------------------------------- 004 複数のアカウントとリージョン
def l004():
    import yaml
    org = yaml.safe_load((WS / "04-regions/fixtures/org.yaml").read_text(encoding="utf-8"))
    net = json.loads((WS / "04-regions/fixtures/network.json").read_text(encoding="utf-8"))
    m = json.loads((ANS / "A01-CLOUD-004/experiment/region.json").read_text(encoding="utf-8"))
    plan = _mod(ANS / "A01-CLOUD-004/plan.py", "plan")

    # 1. 組織
    f = Fig(980, 420, "アカウントを OU に分け、SCP は上の段から全部かかる")
    f.rect(400, 56, 180, 50, fill=C.GRAY_D, stroke=C.GRAY_D)
    f.text(490, 80, "Root", size=13, weight="bold", color=C.WHITE)
    f.text(490, 98, "FullAWSAccess", size=10, color=C.WHITE, mono=True)
    ous = [("Security", 30, C.CORAL_L), ("Infrastructure", 270, C.MUSTARD_L), ("Workloads", 510, C.TEAL_L), ("Sandbox", 770, C.WHITE)]
    nodes = {n["name"]: n for n in org["nodes"]}
    for name, x, col in ous:
        f.line(490, 106, x + 90, 140, color=C.GRAY)
        f.rect(x, 140, 180, 56, fill=col, stroke=C.GRAY_D)
        f.text(x + 90, 164, name, size=12.5, weight="bold")
        f.text(x + 90, 184, "・".join(nodes[name]["scps"]), size=8 if len("・".join(nodes[name]["scps"])) > 26 else 9, mono=True)
    for name, x in [("Prod", 450), ("NonProd", 620)]:
        f.line(600, 196, x + 80, 226, color=C.GRAY)
        f.rect(x, 226, 160, 52, fill=C.TEAL_L, stroke=C.TEAL)
        f.text(x + 80, 248, name, size=12, weight="bold")
        f.text(x + 80, 267, "・".join(nodes[name]["scps"]) or "（なし）", size=9, mono=True)
    pos = {"Security": 30, "Infrastructure": 270, "Sandbox": 800, "Prod": 450, "NonProd": 620}
    y0 = {"Security": 220, "Infrastructure": 220, "Sandbox": 220, "Prod": 300, "NonProd": 300}
    cnt = {}
    for acct, ou in org["accounts"].items():
        k = cnt.get(ou, 0)
        cnt[ou] = k + 1
        x = pos[ou] + (10 if ou in ("Prod", "NonProd") else 20)
        f.pill(x, y0[ou] + k * 30, acct, fill=C.WHITE, color=C.INK, size=10.5)
    path = " → ".join(n for n, _ in plan.scp_path(org, "orders-prod")[:-1])
    f.note(30, 370, 920, 36, f"orders-prod にかかる SCP：{path} の全部の段（どの段にも Allow が要り、どの段の Deny も効く）", size=11)
    f.save(OUT / "regions-org.svg", "組織の木。Rootの下に4つのOUがあり、Workloadsの下にProdとNonProdがある。"
           "orders-prodにはRoot・Workloads・ProdのSCPがかかる")

    # 2. つながるか
    plt = mpl_setup()
    import numpy as np
    names = ["prod", "stg", "dev", "shared", "onprem", "peer-virginia"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key, title in zip(axes, ["tgw", "tgw_yamada"], ["直した案（3つの経路の表）", "山田さんの案（1つの表）"]):
        mm = plan.matrix(net[key])
        grid = np.array([[0.5 if s == d else (1 if mm[(s, d)] else 0) for d in names] for s in names])
        from matplotlib.colors import ListedColormap
        ax.imshow(grid, cmap=ListedColormap([C.WHITE, C.GRAY, C.TEAL]), vmin=0, vmax=1)
        ax.grid(False)
        for i, s in enumerate(names):
            for j, d in enumerate(names):
                if s != d:
                    ax.text(j, i, "○" if mm[(s, d)] else "×", ha="center", va="center", fontsize=10,
                            color=C.WHITE if mm[(s, d)] else C.CORAL)
        ax.set_xticks(range(6), names, rotation=40, ha="right", fontsize=8.5)
        ax.set_yticks(range(6), names, fontsize=8.5)
        ax.set_title(f"{title}：{sum(mm.values())} 組", fontsize=10)
        ax.set_xlabel("宛先", fontsize=9)
    axes[0].set_ylabel("送り元", fontsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "regions-tgw.svg")

    # 3. 同期と非同期
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
    ax = axes[0]
    vals = [m["async_commit_ms"], m["sync_commit_ms"]]
    ax.bar(["非同期", "同期"], vals, color=[C.TEAL, C.CORAL])
    ax.set_yscale("log")
    for i, v in enumerate(vals):
        ax.text(i, v * 1.3, f"{v:.2f} ms" if v < 1 else f"{v:.1f} ms", ha="center", fontsize=9)
    ax.set_ylim(0.03, 400)
    ax.set_title(f"注文1件を確定する時間（往復 {m['ping_far_ms']:.0f} ms の回線）", fontsize=10)
    ax.tick_params(labelsize=9)
    ax = axes[1]
    ca, cs = m["crash_async"], m["crash_sync"]
    ax.bar(["非同期", "同期"], [ca["lost"], cs["lost"]], color=[C.CORAL, C.TEAL])
    ax.text(0, ca["lost"] * 1.03, f"{ca['lost']} 件\n（確定 {ca['acked']} 件のうち）", ha="center", fontsize=9)
    ax.text(1, max(ca["lost"] * 0.03, 30), f"0 件\n（確定 {cs['acked']} 件）", ha="center", fontsize=9)
    ax.set_ylim(0, ca["lost"] * 1.35)
    ax.set_title("主が突然止まったとき、失った確定済みの注文", fontsize=10)
    ax.tick_params(labelsize=9)
    fig.tight_layout()
    mpl_save(fig, OUT / "regions-repl.svg")


# ---------------------------------------------------------------- 005 費用の設計
def l005():
    import numpy as np
    w = _mod(ANS / "A01-CLOUD-005/watch.py", "watch")
    e = _mod(ANS / "A01-CLOUD-005/estimate.py", "estimate")
    fx = WS / "05-cost/fixtures"
    rows = w.load(fx / "billing_2026-12.csv")
    plt = mpl_setup()

    # 1. 日ごとの費用
    by = w.daily(rows, "usage_type")
    days = sorted({d for d, _ in by})
    keys = ["web.small-hours", "NatGateway-Hours", "DataTransfer-Out(GB)", "TimedStorage(GB-Mo)", "NatGateway-Bytes(GB)",
            "Logs-Ingest(GB)", "gpu.large-hours"]
    label = {"web.small-hours": "サーバー", "NatGateway-Hours": "NAT（時間）", "DataTransfer-Out(GB)": "外への転送",
             "TimedStorage(GB-Mo)": "保存", "NatGateway-Bytes(GB)": "NAT（処理した GB）", "Logs-Ingest(GB)": "ログの取りこみ",
             "gpu.large-hours": "GPU（タグなし）"}
    cols = [C.GRAY, C.GRAY_D, C.MUSTARD_L, C.WHITE, C.CORAL, C.MUSTARD, C.TEAL]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    bottom = np.zeros(len(days))
    for k, c in zip(keys, cols):
        v = np.array([by.get((d, k), 0) for d in days])
        ax.bar(range(len(days)), v, bottom=bottom, color=c, edgecolor=C.GRAY_D, linewidth=0.3, label=label[k])
        bottom += v
    for day, key, base, now in w.changes(rows):
        i = days.index(day)
        ax.annotate(label[key], (i, bottom[i]), xytext=(i - 3.5, bottom[i] + 1800), fontsize=8.5,
                    arrowprops=dict(arrowstyle="->", color=C.INK, lw=0.8))
    ax.set_xticks(range(0, len(days), 2), [d[-2:] for d in days[::2]], fontsize=8.5)
    ax.set_xlabel("12月の日", fontsize=9)
    ax.set_ylabel("円／日", fontsize=9)
    ax.set_ylim(0, bottom.max() * 1.35)
    ax.legend(fontsize=7.5, ncol=4, loc="upper left")
    ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "cost-daily.svg")

    # 2. 訪問あたりのバイト数
    m = json.loads((fx / "measured.json").read_text())
    t = json.loads((fx / "traffic.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3), gridspec_kw={"width_ratios": [3, 2]})
    ax = axes[0]
    cases = [("圧縮なし\n（毎回）", "plain", False), ("圧縮あり\n初めての人", "tuned", False), ("圧縮あり\n戻ってきた人", "tuned", True)]
    menu, photo = [], []
    for _, mode, ret in cases:
        mm = m[mode]
        if ret:
            menu.append(mm["menu.json/revalidate"]["body"] + mm["menu.json/revalidate"]["header"])
            photo.append(8 * (mm["photo.bin/revalidate"]["body"] + mm["photo.bin/revalidate"]["header"]))
        else:
            menu.append(mm["menu.json/first"]["body"] + mm["menu.json/first"]["header"])
            photo.append(8 * (mm["photo.bin/first"]["body"] + mm["photo.bin/first"]["header"]))
    xs = range(3)
    ax.bar(xs, [v / 1024 for v in photo], color=C.MUSTARD, label="写真 8 枚")
    ax.bar(xs, [v / 1024 for v in menu], bottom=[v / 1024 for v in photo], color=C.TEAL, label="メニュー（JSON）")
    for i in xs:
        tot = (menu[i] + photo[i]) / 1024
        ax.text(i, tot + 40, f"{tot:,.0f} KB" if tot > 10 else f"{(menu[i] + photo[i]):,} バイト", ha="center", fontsize=8.5)
    ax.set_xticks(list(xs), [c[0] for c in cases], fontsize=8.5)
    ax.set_ylabel("1回の訪問で外へ出る KB", fontsize=9)
    ax.set_ylim(0, 3000)
    ax.legend(fontsize=8)
    ax.tick_params(labelsize=8.5)
    ax = axes[1]
    gb = [e.monthly_transfer_gb(m, "plain", t), e.monthly_transfer_gb(m, "tuned", t)]
    ax.bar(["直す前", "直した後"], gb, color=[C.CORAL, C.TEAL])
    for i, v in enumerate(gb):
        ax.text(i, v + 30, f"{v:,.0f} GB", ha="center", fontsize=9)
    ax.set_ylim(0, max(gb) * 1.25)
    ax.set_title("1か月に外へ出る量（60万回の訪問）", fontsize=9.5)
    ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "cost-bytes.svg")

    # 3. 見積もりの内訳
    p = json.loads((fx / "prices.json").read_text(encoding="utf-8"))
    res = []
    for mode, lv, nat_gb in [("plain", "DEBUG", 12400), ("tuned", "INFO", 600)]:
        u = {"compute_hours": {"web.small": 2880}, "nat_hours": 1440, "nat_gb": nat_gb, "transfer_gb": e.monthly_transfer_gb(m, mode, t),
             "log_gb": e.monthly_log_gb(m["log_bytes_per_request"][lv], t["api_requests"]), "storage_gb": 260}
        res.append(e.estimate(u, p))
    items = ["compute:web.small", "nat", "transfer", "logs", "storage"]
    names = {"compute:web.small": "サーバー", "nat": "NAT", "transfer": "外への転送", "logs": "ログ", "storage": "保存"}
    cl = [C.GRAY, C.CORAL, C.MUSTARD, C.TEAL, C.WHITE]
    fig, ax = plt.subplots(figsize=(10, 2.6))
    for row, r in enumerate(res):
        left = 0
        for it, c in zip(items, cl):
            v = r["items"][it]
            ax.barh(row, v, left=left, color=c, edgecolor=C.GRAY_D, linewidth=0.4, label=names[it] if row == 0 else None)
            if v > 6000:
                ax.text(left + v / 2, row, f"{names[it]}\n{v / 10000:.1f}万", ha="center", va="center", fontsize=8)
            left += v
        ax.text(left + 2000, row, f"{r['total']:,} 円", va="center", fontsize=9.5, weight="bold")
    ax.set_yticks([0, 1], ["直す前", "直した後"], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, res[0]["total"] * 1.2)
    ax.set_xlabel("1か月の見積もり（円・練習用の単価）", fontsize=9)
    ax.legend(fontsize=8, ncol=5, loc="lower right")
    ax.tick_params(labelsize=8.5)
    fig.tight_layout()
    mpl_save(fig, OUT / "cost-estimate.svg")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["001"]:
        globals()[f"l{w}"]()
