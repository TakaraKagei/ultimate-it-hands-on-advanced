"""15章の図を作る。 python 2-materials/tools/figs/ch15.py [レッスン番号...]"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from figlib import C, Fig, mpl_save, mpl_setup  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "2-materials/lessons/advanced/15-aidev/img"
ANS = ROOT / "2-materials/answers/advanced/aidev"


# ---------------------------------------------------------------- 001 エージェントを作る
def l001():
    tr = json.loads((ANS / "A01-AIDEV-001/experiment/transcript.json").read_text(encoding="utf-8"))
    cmp_ = json.loads((ANS / "A01-AIDEV-001/experiment/compare.json").read_text(encoding="utf-8"))

    # 1. ループの形
    f = Fig(1000, 360, "エージェントの正体：道具を使うループ（モデルは何も実行しない）")
    f.box(40, 70, 200, 90, "モデル", fill=C.MUSTARD_L, stroke=C.MUSTARD, size=15, sub="次にすることを決める")
    f.box(400, 70, 200, 90, "自分のプログラム", fill=C.TEAL_L, stroke=C.TEAL, size=14, sub="agent.py のループ")
    f.box(760, 70, 200, 90, "道具", fill=C.WHITE, stroke=C.GRAY_D, size=15, sub="tools.py（読む・直す・テスト）")
    f.arrow(400, 95, 242, 95, label="会話を全部送る（毎回）", label_size=10.5)
    f.arrow(242, 135, 400, 135, label="tool_use（名前と入力）", label_size=10.5)
    f.arrow(602, 95, 758, 95, label="動かす", label_size=10.5)
    f.arrow(758, 135, 602, 135, label="結果・エラー", label_size=10.5)
    f.rect(400, 200, 200, 120, fill=C.WHITE, stroke=C.GRAY_D, rx=6)
    f.text(500, 220, "messages（会話）", size=11, weight="bold")
    for i, (t, col) in enumerate([("user：頼みごと", C.GRAY_D), ("assistant：tool_use", C.MUSTARD), ("user：tool_result", C.TEAL), ("… 毎回ふえる", C.GRAY_D)]):
        f.text(500, 242 + i * 20, t, size=10.5, color=col)
    f.note(40, 210, 330, 110, "stop_reason が tool_use の間は回る。\nend_turn なら終わり。\n回数の上限・エラーの返し方・\n結果の長さは、自分のプログラムが決める", size=11)
    f.note(640, 210, 320, 110, "モデルが受け取るのは、\n道具の名前・説明・input_schema だけ。\n道具の中身のコードは見えない", size=11)
    f.save(OUT / "agent-loop.svg", "モデルは道具を使いたいときにtool_useを返し、自分のプログラムが道具を動かして結果を返す。会話は毎回すべてモデルに送られ、少しずつ長くなる")

    # 2. 1 回の流れ
    f = Fig(1000, 470, "まねのモデルが、お店のテストを直すまで（自分の agent.py で動かした 7 回）")
    msgs = tr["messages"]
    rows = []
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        uses = [b for b in m["content"] if b["type"] == "tool_use"]
        res = msgs[i + 1]["content"] if i + 1 < len(msgs) else []
        rows.append((uses, res))
    for k, (uses, res) in enumerate(rows):
        y = 64 + k * 56
        f.text(40, y + 26, f"{k + 1} 回目", size=11, anchor="start", weight="bold")
        f.text(112, y + 26, f"{tr['requests'][k]:,} 文字", size=10, anchor="start", color=C.GRAY_D, mono=True)
        if not uses:
            f.box(220, y + 6, 740, 36, "end_turn：直しました。テストはすべて通りました", fill=C.TEAL_L, stroke=C.TEAL, size=11)
            continue
        w = 740 / len(uses)
        for j, u in enumerate(uses):
            r = res[j]
            bad = r.get("is_error")
            arg = json.dumps(u["input"], ensure_ascii=False)
            arg = arg if len(arg) < 28 else arg[:26] + "…}"
            lines = str(r.get("content", "")).strip().splitlines()
            last = "・".join(lines) if u["name"] == "list_files" else lines[-1]
            last = last[:44]
            f.box(220 + j * w, y + 6, w - 8, 36, f"{u['name']} {arg}", fill=C.CORAL_L if bad else C.WHITE,
                  stroke=C.CORAL if bad else C.GRAY_D, size=10.5, sub=("エラー：" if bad else "→ ") + last)
    f.save(OUT / "agent-trace.svg", "1回目にテストを動かして3件の失敗を見つけ、2回目は違う場所を読んでエラーになる。一覧を見て2つのファイルを同時に読み、直してテストを通し、7回目に終わる")

    # 3. 送った文字数
    plt = mpl_setup()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    keys = list(cmp_)
    n = len(cmp_[keys[0]])
    xs = range(1, n + 1)
    for key, col, off in ((keys[1], C.CORAL, -0.2), (keys[0], C.TEAL, 0.2)):
        ax.bar([x + off for x in xs], cmp_[key], width=0.38, color=col, label=f"{key}（合計 {sum(cmp_[key]):,} 文字）")
    ax.set_xticks(list(xs))
    ax.set_xticklabels([f"{x} 回目" for x in xs])
    ax.set_ylabel("1 回に送った文字数")
    ax.set_title("会話は毎回すべて送る。テストの長い出力をそのまま返すと、そのあとの回がずっと重い", loc="left", fontsize=10.5)
    ax.legend(fontsize=9.5, loc="upper left")
    fig.tight_layout()
    mpl_save(fig, OUT / "agent-chars.svg")


if __name__ == "__main__":
    which = sys.argv[1:] or ["001"]
    for w in which:
        globals()[f"l{w}"]()
