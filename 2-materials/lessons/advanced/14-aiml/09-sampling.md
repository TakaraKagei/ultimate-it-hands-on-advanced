---
id: A01-AIML-009
title: 文の作り方を選ぶ（温度・top-k・top-p）
level: 上級
area: AI・機械学習
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  numpy: "2.5"
sources:
  - title: "Holtzman et al.：The Curious Case of Neural Text Degeneration（top-p）"
    url: "https://arxiv.org/abs/1904.09751"
  - title: "Fan, Lewis, Dauphin：Hierarchical Neural Story Generation（top-k）"
    url: "https://arxiv.org/abs/1805.04833"
  - title: "Claude Docs：Migrating to API version 2026-10-21（Sampling parameters are removed）"
    url: "https://platform.claude.com/docs/en/api/migration-2026-10-21"
---

# 文の作り方を選ぶ（温度・top-k・top-p）

## このページでできるようになること

- 言語モデルが出すのは「次のトークンの確率」で、文はそこから選んで作ることを説明できる
- 温度・top-k・top-p を実装し、確率の形がどう変わるかを説明できる
- 作った文の「らしさ」と「多様さ」を測り、設定の良し悪しを数で比べられる
- 用途に合わせて、文の作り方を選べる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `14-aiml/09-sampling/review/buggy_sampling.py` | 最初からある（`A01-AIML-009-R1`で調べる） |
| `14-aiml/08-tiny-gpt/` | 14章08で作った小さなGPTを使う |
| `14-aiml/09-sampling/sampling.py` | 自分で作る（`A01-AIML-009-H1`） |
| `14-aiml/09-sampling/measure.py` | 自分で作る（`A01-AIML-009-H2`） |

## 案件の場面

!!! case "相談　同じ質問には同じ答え、でもキャッチコピーは毎回ちがう案がほしい"

    **佐倉さんより：**
    問い合わせ係のAIには、同じ質問に毎回同じように答えてほしいです。でも、新商品のキャッチコピーを考えてもらうときは、毎回ちがう案がほしい。同じAIで、どうしてこんなにふるまいが変わるんでしょう。

14章08のGPTは、次のトークンの**確率**を出しました。そこから1つを選ぶ方法を変えると、同じモデルでも、文の性格が大きく変わります。このレッスンでは、選び方を作って、測って、比べます。

## まずイメージをつかもう

!!! analogy "例えると"

    回転盤（ルーレット）を回して、次のトークンを決めるとします。区切りの大きさが、確率です。

    - **温度**：つまみで、区切りの大きさの差を変える。温度を下げると、大きい区切りがもっと大きくなる。上げると、どの区切りも同じくらいになる
    - **top-k**：大きい順に k 個の区切りだけを残し、ほかを消してから回す
    - **top-p**：大きい順に区切りを足していき、合わせて p（たとえば8割）になったところで、残りの細い区切りを消す

    **例えが合わないところ：** 本物の回転盤は1回ずつ止まるだけですが、言語モデルは、選んだトークンを入力に足して、次の回転盤を作り直します。1回の選び方のくせが、文全体に積み重なります。

![カフェのカウンターに置かれた、区切りの大きさがちがう回転盤と、つまみを回す店員](img/wheel.webp)
<p class="fig-caption">区切りの大きさが確率、つまみが温度です。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 確率 | 0 から 1 の数。全部の場合を足すと 1 |
| 乱数 | 決まった確率で、どれかを選ぶ。種を決めると、毎回同じ選び方になる |
| 次のトークンの確率 | 言語モデルは、語彙のすべてのトークンに確率を付けて返す |
| 指数関数 | e の x 乗。少しの差が、大きな差になる |
| 並べ替え | 確率の大きい順に並べると、上位を選びやすい |

### 温度：確率の差を、強めたり弱めたりする

logits（点数）を温度 T で割ってから softmax します。

```text
p_i ＝ exp(z_i ÷ T) ÷ Σ exp(z_j ÷ T)
```

- T ＝ 1：モデルが出したとおりの確率
- T ＜ 1：差が広がり、いちばん高いトークンが選ばれやすくなる。T → 0 では、いつもいちばん高いものを選ぶ（**貪欲法**）
- T ＞ 1：差が縮まり、低いトークンも選ばれやすくなる

![温度0.5・1.0・2.0のときの、次のトークンの確率](img/samp-temp.svg)
<p class="fig-caption">14章08のGPTで、「ファイルを作って、コードを」の次のトークンです。温度0.5では「書」が70%、2.0では5%になりました。</p>

### top-k と top-p：低い確率のトークンを切る

確率の低いトークンは、1つ1つはめったに選ばれません。でも、数が多いので、**どれか1つ**が選ばれることは、よくあります。それが、文が急におかしくなる原因の1つです。そこで、低い確率のトークンを切ってから選びます。

![top-kとtop-pの図。上から3個、または足して50%以上になるまでを残す](img/samp-filter.svg)
<p class="fig-caption">top-k は数が決まっています。top-p は、確率がとがっているときは少なく、平らなときは多く残します。</p>

```mermaid
flowchart LR
  A["logits"] --> B["÷ 温度"]
  B --> C["softmax"]
  C --> D["top-k：上から k 個"]
  D --> E["top-p：足して p 以上まで"]
  E --> F["合計1に直す"]
  F --> G["1つ選ぶ"]
  G -- "選んだトークンを入力に足す" --> A
```

!!! question "考えてみよう　`A01-AIML-009-Q1`"

    同じ書き出しから、50トークンの文を8本作ります。温度を0・1.0・2.0にすると、次の2つはどうなると思いますか。

    - **多様さ**：8本の文の中に、ちがう言い回しがどれだけあるか
    - **らしさ**：モデル自身から見て、もっともらしい文か（モデルが、選んだトークンに付けた確率）

    予想してから、「測ってみよう」の図を見てください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>サンプリング | 確率にしたがって、次のトークンを選ぶこと |
| <span class="term-star">★</span>温度 | logits を割る数。低いほど決まった答え、高いほどばらばらな答えになる |
| <span class="term-star">★</span>貪欲法 | いつも、いちばん確率の高いトークンを選ぶ方法。温度0にあたる |
| ☆top-k | 確率の高い k 個だけから選ぶ方法 |
| ☆top-p（nucleus） | 確率の高い順に足して p 以上になるまでのトークンだけから選ぶ方法 |

## 自分で作ろう　`A01-AIML-009-H1`

**作るファイル：** `14-aiml/09-sampling/sampling.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 14-aiml/09-sampling/sampling.py
```

<!-- design:14-aiml/09-sampling/sampling.py -->
| 作るもの | すること |
|---|---|
| `probs(logits, temperature=1.0)` | logits を温度で割ってから softmax した確率を返す。温度0のときは、いちばん大きいものだけ1、ほかは0 |
| `top_k(p, k)` | 確率の高い `k` 個だけを残し（同じ確率なら番号の小さいほう）、合計1に直した配列を返す |
| `top_p(p, threshold)` | 確率の高い順に足していき、合計が `threshold` 以上になるまでのトークンを残して、合計1に直す。最低1個は残す |
| `choose(logits, rng, temperature=1.0, k=None, threshold=None)` | 温度 → top-k → top-p の順にかけて、`rng.choice` で1つ選び、番号（int）を返す。`k`・`threshold` が None なら、その切り方はしない |

ヒント：`np.argsort(-p, kind="stable")` で、確率の高い順の番号が得られます。`np.cumsum` で足した値が求まります。
<!-- /design -->

```bash
python check.py A01-AIML-009-H1
```

## 自分で作ろう　`A01-AIML-009-H2`

文を作り、測る道具を作ります。モデルは「トークンの番号のリスト → 次のトークンの logits」を返す関数 `next_logits` として受け取ります。こうしておくと、14章08のGPTでも、ほかのモデルでも使えます。

**作るファイル：** `14-aiml/09-sampling/measure.py`（`sampling.py` を使う）

<!-- design:14-aiml/09-sampling/measure.py -->
| 作るもの | すること |
|---|---|
| `generate(next_logits, ids, n, rng, **options)` | `ids` の続きを `n` トークン作り、合わせたリストを返す。`options`（temperature・k・threshold）は `sampling.choose` に渡す |
| `distinct_n(seqs, n=2)` | 列のリスト `seqs` の n-gram（連続する n 個の組）を全部集め、その中の種類の数の割合を返す（多様さ）。n-gram がなければ0 |
| `repeat_rate(seq, n=4)` | 1つの列の n-gram のうち、同じ列の前のほうに、すでに出てきたものの割合を返す（くり返し）。n-gram がなければ0 |
| `avg_logprob(next_logits, ids, start)` | `ids[start:]` の各トークンについて、それより前のトークンからモデルが付けた確率（温度1）の log を求め、その平均を返す（らしさ） |
<!-- /design -->

```bash
python check.py A01-AIML-009-H2
```

## 測ってみよう

14章08のGPTを500回学習させて（評価の損失がいちばん低かったところ）、設定を変えて文を作ります（2分ほど）。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace/14-aiml/09-sampling
python -c "
import sys; sys.path[:0] = ['../08-tiny-gpt', '../05-tokenizer']
import numpy as np, bpe, gpt, train, measure
tr = open('../05-tokenizer/data/train.txt', encoding='utf-8').read()
tok = bpe.BPE(); tok.train(tr, 512)
cfg = dict(vocab=512, ctx=64, d=64, n_heads=4, n_layers=2)
P, _ = train.train(np.array(tok.encode(tr)), cfg, steps=500)
def next_logits(ids):
    return gpt.forward(P, cfg, np.array([ids[-64:]]))[0].data[0, -1]
prompt = tok.encode('このレッスンでは、')
for opt in [dict(temperature=0), dict(temperature=0.7), dict(temperature=2.0), dict(threshold=0.5)]:
    seqs = [measure.generate(next_logits, prompt, 50, np.random.default_rng(s), **opt) for s in range(8)]
    new = [s[len(prompt):] for s in seqs]
    print(opt, '多様さ', round(measure.distinct_n(new), 3),
          'らしさ', round(np.mean([measure.avg_logprob(next_logits, s, len(prompt)) for s in seqs]), 3))
    print('  ', tok.decode(seqs[0]))
"
```

下の図と表は、教材を作るときに、14の設定で8本ずつ作って測った結果です。

![左：設定ごとの多様さとらしさ。右：温度とくり返し・文字化けの割合](img/samp-trade.svg)
<p class="fig-caption">左：右上ほど良いのですが、温度を変えるだけでは、多様さを上げるとらしさが下がります。右：温度の低い文はくり返し、高い文は文字化けしました。</p>

| 設定 | 多様さ | くり返し | らしさ | 文字化け |
|---|---|---|---|---|
| 温度0（貪欲法） | 0.09 | 12.8% | −1.36 | 1.9% |
| 温度0.3 | 0.59 | 7.7% | −1.27 | 0.2% |
| 温度0.7 | 0.88 | 0.0% | −1.84 | 0.4% |
| 温度1.0 | 0.92 | 0.5% | −2.68 | 0.5% |
| 温度2.0 | 1.00 | 0.0% | −5.64 | 7.1% |
| top-k 10（温度1） | 0.83 | 0.3% | −1.93 | 1.2% |
| top-p 0.5（温度1） | 0.76 | 1.1% | −1.50 | 1.4% |
| top-p 0.8（温度1） | 0.86 | 0.3% | −1.93 | 0.7% |

- 温度0では、8本が全部同じ文になりました（多様さ0.09）。しかも1本の中で、同じ言い回しをくり返しました
- 温度を上げると多様さは上がりますが、2.0では、らしさが大きく下がり、文字化け（�）が7%に増えました。バイト単位のトークン（14章05）が、でたらめにつながったためです
- top-k・top-p は、温度1のまま、低い確率のトークンを切ります。強く切ったとき（`k=3`、`p=0.5`）は、同じくらいの多様さの温度より、らしさが少し高くなりました。弱く切ったときは、温度より少し低いこともありました。8本ずつの小さな実験なので、差はわずかです

![設定ごとに作らせた文の例](img/samp-texts.svg)
<p class="fig-caption">小さなモデルなので、どの設定でも意味の通る文にはなりません。それでも、くり返し・でたらめ・その間、という性格の違いは見えます。</p>

!!! question "考えてみよう　`A01-AIML-009-Q2`"

    - 佐倉さんの「問い合わせ係」と「キャッチコピー」には、それぞれどんな設定が合うと思いますか。
    - 温度0（いつもいちばん確率の高いトークン）でも、同じ言い回しのくり返しになりました。いちばん確率の高いトークンを選び続けているのに、なぜ良い文にならないのでしょうか。

!!! info "現場では"

    Claude API の新しい版（2026-10-21）では、`temperature`・`top_p`・`top_k` を送るとエラーになります。送らなければ、温度1.0などの決められた値で選ばれます。Claude 4.7 以降のモデルは、もともとこの決められた値しか受け付けません（Claude Docs の移行ガイドより）。同じガイドには、代わりになる設定はないとも書かれています。
    つまり、最近のClaudeでは「温度を0にして、毎回同じ答えにする」ことはできません。答えをそろえたいときは、指示をはっきり書く、出力の形式を決める（構造化出力）、答えを評価して確かめる（14章11）、といった方法を使います。サービスによって選べることは違うので、使うときに公式ドキュメントで確かめましょう。

## AIの仕事を確かめよう

くり返しを減らす「くり返しペナルティ」を、Claude Codeに足してもらいましょう。

```text
1-workspace/14-aiml/09-sampling/sampling.py の choose に、引数 penalty=1.0 と recent=None を足してください。
recent（これまでのトークンのリスト）に出てきたトークンの logits を、正なら penalty で割り、負なら penalty 倍してから、
今までと同じ手順で選ぶようにしてください。penalty=1.0 のときは、今と全く同じ動きにしてください。
どう確かめたかも教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 今の動きを変えていないか | `penalty=1.0` で、同じ乱数なら前と同じ番号を選ぶか。`python check.py A01-AIML-009-H1` が合格するか |
| くり返しが減ったか | 温度0で、`penalty` を1.0・1.3・2.0にして、`repeat_rate` を測る |
| 代わりに失うものはないか | `avg_logprob`（らしさ）も一緒に測る。「の」「を」のように、何度も出るのが自然なトークンまで減らしていないか |

## レビューしよう　`A01-AIML-009-R1`

山田さんの `review/buggy_sampling.py` は「温度をいくつにしても、文の雰囲気が変わらない。それと、top-p を0.5にすると、ときどきエラーで止まる」そうです。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace/14-aiml/09-sampling
python -c "
import sys; sys.path.insert(0, 'review')
import numpy as np, buggy_sampling as B
z = np.array([2.0, 1.0, 0.5, 0.0, -1.0])
for t in (0.3, 1.0, 3.0):
    print('温度', t, B.probs(z, t).round(3))
print(B.choose(z, np.random.default_rng(0), threshold=0.5))
"
```

- 誤りを見つけて、直してください。誤りはいくつありましたか。
- top-p でエラーになるのは、どんな確率のときですか。

## Claudeと答え合わせしよう

```text
A01-AIML-009-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 言語モデルが出すのは、次のトークンの確率。文は、そこから選んで作る
    - 温度は確率の差を強めたり弱めたりし、top-k・top-p は低い確率のトークンを切る
    - 「らしさ」と「多様さ」は、両方は取れない。測って、用途に合う設定を選ぶ
    - いちばん確率の高いトークンを選び続けても、良い文になるとは限らない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 温度を変えても確率が変わらない | softmax の**前**に、logits を温度で割っているか |
| 温度0で、0での割り算になる | 温度0は、割らずに「いちばん大きいものだけ1」にする |
| top-p で、確率が全部 `nan` になる | 1つも残らない場合がないか。いちばん高いトークンは必ず残す |
| `rng.choice` が「確率の合計が1でない」と言う | 切ったあと、合計1に直したか |
| 毎回、結果が違う | 乱数の `seed` を固定しているか |

!!! next "次のレベル"

    小さなモデルが意味の通る文を作れないのは、知識が足りないからでした。次のレッスンでは、モデルを学習し直さずに、必要な知識を探して渡す方法（RAG）を作ります。森社長の「社内の文章を使うAI」に、いちばん近い答えです。
