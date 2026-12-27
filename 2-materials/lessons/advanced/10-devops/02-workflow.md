---
id: A01-DEVOPS-002
title: ワークフローを育てる（速く・安く・必ず通る CI）
level: 上級
area: DevOps
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  docker: "29"
  python: "3.14"
  pyyaml: "6.0"
sources:
  - title: "GitHub Docs：ワークフローの再利用"
    url: "https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows"
  - title: "GitHub Docs：ワークフローの書き方（matrix・paths）"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax"
  - title: "GitHub Docs：依存のキャッシュ"
    url: "https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching"
  - title: "GitHub Docs：同時に動かす数の制御（concurrency）"
    url: "https://docs.github.com/en/actions/how-tos/writing-workflows/choosing-when-your-workflow-runs/control-the-concurrency-of-workflows-and-jobs"
  - title: "GitHub Docs：GitHub Actions の請求"
    url: "https://docs.github.com/en/billing/concepts/product-billing/github-actions"
---

# ワークフローを育てる（速く・安く・必ず通る CI）

## このページでできるようになること

- ワークフローの YAML を読み、ジョブの数・待つ時間・値段を、使う前に計算できる
- 測った時間を使ってテストを分け、キャッシュのキーを正しく決められる
- ブランチの保護の必須のチェックと、動かない条件の組み合わせで起きる事故を防げる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `10-devops/02-workflow/project/` | 最初からある。小さな見本のアプリと、テスト 24 ファイル |
| `10-devops/02-workflow/project/.github/workflows/` | 最初からある。山田さんの CI・直した CI・再利用するワークフロー（GitHub には置かない） |
| `10-devops/02-workflow/tools/ci_lab.py` | 最初からある。テストと依存の手順を、コンテナで本当に動かして測る |
| `10-devops/02-workflow/fixtures/ci_measured.json`・`usage.json` | 最初からある。測った時間と、1か月の見込み |
| `10-devops/02-workflow/tools/ci_report.py` | 最初からある。自分の計算で、2 つの CI を比べる |
| `10-devops/02-workflow/review/yamada_ci.md` | 最初からある（`A01-DEVOPS-002-R1`で調べる） |
| `10-devops/02-workflow/plan.py` | 自分で作る（`A01-DEVOPS-002-H1`） |
| `10-devops/02-workflow/shard.py` | 自分で作る（`A01-DEVOPS-002-H2`） |

## 案件の場面

!!! case "相談　CI が遅くて高い"

    **北村CTOより：**
    CI が 1 回 3 分かかり、待っている間に集中が切れると、開発の人たちから声が出ています。請求も増えました。ドキュメントを直しただけなのにマージできない、という話もあります。

    **森社長より：**
    速く、安く、そして必ず確かめる。この 3 つを同時にできますか。

## まずイメージをつかもう

!!! analogy "例えると"

    開店前の厨房で、1人が皿洗いから盛りつけまで全部を順にやると、時間がかかります。

    - 料理人を増やして、同じくらいの量ずつ分ける（テストを、測った時間で分ける）
    - 毎朝作るソースを、作り置きの瓶から使う（キャッシュ）
    - 出口で旗を持つ人を1人決め、その旗で「開店してよい」を決める（必須のチェックは、いつも動く1つのジョブに）

    **例えが合わないところ：** CI のランナーは、借りた分だけお金がかかります。OS によって 1 分の値段が大きく違い、同じ手順を何度も動かすと、そのたびに払います。

![左では料理人が皿洗いから盛りつけまで1人で順に行う。右では3人が同じ量の皿を並んで受け持ち、棚のソースの瓶を使い、出口で1人が旗を持つ](img/workflow.webp)
<p class="fig-caption">分ける・作り置きを使う・合図を1つにする。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| ワークフロー・ジョブ・ステップ | ワークフローは YAML で書く。ジョブは別々のランナーで同時に動き、`needs` で順番を決める。ステップはジョブの中で順に動く（05章・中級） |
| matrix | 値の組み合わせごとに、同じジョブをいくつも作る |
| ブランチの保護 | 決めたチェックが通らないと、マージできないようにする |
| YAML の落とし穴 | PyYAML は `on:` のキーを真偽値の True として読む（古い YAML の決まり）。自分で読むときは直す |

### 時間とお金を決めるもの

- **待つ時間**：ジョブは同時に動くので、`needs` でつながった、いちばん長い道で決まる
- **値段**：ジョブごとの時間の合計 × ランナーの 1 分の値段。GitHub の文書の値段（2026-12-26 に確認）は、Linux（2 コア）0.006 ドル、Windows（2 コア）0.010 ドル、macOS（3〜4 コア）0.062 ドル。標準のランナーは、公開リポジトリでは無料
- **回数**：push のたびに動く。動かなくてよい変更や、上書きされた古い push でも動かすと、その分払う

### GitHub Actions の道具

| 道具 | GitHub の文書にあること |
|---|---|
| 再利用するワークフロー | `on: workflow_call` を書く。呼ぶ側は、ジョブの `uses:` に `{owner}/{repo}/.github/workflows/{filename}@{ref}` を書く（ステップの中では呼べない）。つなげられるのは最大 10 段。同じ組織の中なら `secrets: inherit` で秘密を渡せる |
| matrix の include・exclude | exclude のあとに include を処理する。include の項目は、元の値を書きかえずに足せる組み合わせに足し、どこにも足せなければ新しい組み合わせにする |
| キャッシュ | `key` が合わなければ、`restore-keys` の前方一致で、いちばん新しいものを使う。7 日を超えて使われないものは消える。既定の上限はリポジトリごとに 10 GB。使えるのは、今のブランチか既定のブランチで作ったもの |
| concurrency | 同じ group の、待っている実行は取り消される。`cancel-in-progress: true` なら、動いている実行も取り消す |
| paths | `*` と `**` が使える。`paths` と `paths-ignore` は、同じきっかけに両方は書けない。外したいものは `paths` の中で `!` を付ける |

### 必須のチェックの落とし穴

GitHub の文書では、paths やブランチの条件でワークフローが動かなかったとき、そのチェックは「Pending」のまま残ります。そのチェックを必須にしていると、マージできなくなります。

直し方の1つは、ワークフローはいつも動かし、中で「コードが変わったか」を調べて、重いジョブだけを飛ばすことです。必須にするのは、いつも最後に動く1つのジョブ（`ok`）にします。

!!! question "考えてみよう　`A01-DEVOPS-002-Q1`"

    - 山田さんの CI は `on: push` と `on: pull_request` の両方を書いています。PR を出しているブランチに push すると、何回動きますか。それは、なぜ値段に効きますか。
    - テストを名前の順に分けると、なぜ待つ時間が縮みにくいのですか。自分の `makespan` の結果で説明してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>再利用するワークフロー | `workflow_call` で、ほかのワークフローから呼べるようにしたワークフロー |
| <span class="term-star">★</span>必須のチェック | ブランチの保護で、通らないとマージできないようにしたチェック |
| <span class="term-star">★</span>テストの分割（シャーディング） | テストをいくつかの組に分け、別々のランナーで同時に動かすこと |
| ☆クリティカルパス | 順番につながった中で、いちばん長い道。全体の待つ時間を決める |
| ☆キャッシュのキー | 中身（依存の一覧など）のハッシュから作る名前。中身が変われば、別のキーになる |

## 自分で作ろう　`A01-DEVOPS-002-H1`

**作るファイル：** `10-devops/02-workflow/plan.py`（作業フォルダ`1-workspace`の中）

<!-- design:10-devops/02-workflow/plan.py -->
| 作るもの | すること |
|---|---|
| `load(path)`・`events(wf)` | YAML を読む（True のキーを `"on"` に直す）・きっかけの名前の一覧 |
| `expand(matrix)` | 組み合わせの一覧。exclude で消してから、include を足す（足せなければ新しい組み合わせ）。matrix がなければ `[{}]` |
| `instances(wf)` | `{ジョブ名: [組み合わせ]}` |
| `schedule(wf, seconds)` | ランナーは何台でもあるとして、各ジョブの終わる秒・全体の秒・いちばん長い道 |
| `billed_usd(runs, prices)` | `[(ランナー, 秒)]` を、1 分の値段で足す |
| `glob_re(pattern)`・`included(patterns, path)`・`runs(wf, event, branch, changed)` | paths の書き方（`<strong>/<code>・</code></strong>`・`*`・`?`・`!`）と、そのワークフローが動くか |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-DEVOPS-002-H1
```

## 自分で作ろう　`A01-DEVOPS-002-H2`

**作るファイル：** `10-devops/02-workflow/shard.py`

<!-- design:10-devops/02-workflow/shard.py -->
| 作るもの | すること |
|---|---|
| `naive(files, n)` | 名前の順に、前から同じ数ずつ（余りは後ろの組へ） |
| `lpt(timings, n)` | 長いものから順に、今いちばん合計が少ない組へ |
| `makespan(shards, timings)` | いちばん長い組の合計 |
| `cache_key(prefix, *contents)` | 中身をつないだ SHA-256 の先頭 16 文字 |
| `restore(key, restore_keys, caches, branch, default)` | 今のブランチか既定のブランチのものだけ。同じキー → 前方一致のいちばん新しいもの → None |
| `pending(required, reported)` | 必須なのに結果が来ないチェック |
<!-- /design -->

```bash
python check.py A01-DEVOPS-002-H2
```

## 測ってみよう

```bash
python 10-devops/02-workflow/tools/ci_lab.py      # 測り直したいとき（約 3 分。結果は fixtures にある）
python 10-devops/02-workflow/tools/ci_report.py
```

`ci_lab.py` は、テスト 24 ファイル（教材用に、中身のかわりに決まった時間かかる処理）を、コンテナで動かします。

| 測ったこと | 結果 |
|---|---|
| 1 つのコンテナで順に | 94.77 秒 |
| 4 つに分ける：名前の順に 6 個ずつ | 32.96 秒（いちばん長い組が足を引っぱる） |
| 4 つに分ける：測った時間で、長いものから | 24.15 秒（どの組も約 24 秒） |
| 依存の手順：キャッシュなし・あり | 15.2 秒・0.16 秒 |

![テスト24ファイルを4つに分けた図。名前の順では一番長い組が32.55秒、長いものから詰めるとどの組も約23.7秒](img/ci-shard.svg)
<p class="fig-caption">同じ 4 台でも、分け方で待つ時間が変わる。分けるには、測った時間が要る。</p>

| 比べたこと | 山田さん | 直した後 |
|---|---|---|
| ジョブの数 | 9（3 OS × 3 Python） | 16（Linux だけ・Python 3 つ × 4 組 + 4） |
| 待つ時間 | 185 秒 | 117 秒 |
| 1 回の値段 | 0.72 ドル | 0.043 ドル |
| 1か月の見込み（非公開のリポジトリ） | 779 ドル（1080 回） | 14.7 ドル |
| ドキュメントだけの変更 | 必須のチェックが Pending でマージできない | `ok` が通る |

![直したCIのジョブの流れ。changes、lint、12個のtest、build、okの順で、待つ時間は約117秒](img/ci-flow.svg)
<p class="fig-caption">いちばん長い道（changes → lint → test → build → ok）が待つ時間を決める。</p>

![1か月の見込み。山田さんの案は779ドルで、そのうちmacOSが619ドル。直した後は14.7ドル](img/ci-cost.svg)
<p class="fig-caption">値段の 8 割は macOS。すべての push で、すべての OS を動かす必要があるかを考える。</p>

!!! question "考えてみよう　`A01-DEVOPS-002-Q2`"

    - 直した CI でも、build はテストが終わるまで始まりません。待つ時間をさらに縮めるには、`needs` をどう変えますか。変えたときの危うさも書いてください。
    - Windows と macOS での確かめを、すべてやめてよいでしょうか。いつ・どこで動かすのがよいか、考えを書いてください。

!!! info "現場では"

    CI は、時間と値段を測って育てます。テストの時間を記録して分け方に使い、依存の一覧のハッシュでキャッシュし、上書きされた PR の実行は取り消します。
    同じ手順は、コピーではなく再利用するワークフローにまとめ、直すときは1か所で直します。必須のチェックは、いつも動くジョブにします。

## AIの仕事を確かめよう

```text
この GitHub Actions のワークフローを、速く安くしてください。
（ci_yamada.yml を貼る）
```

| 確かめること | どう確かめるか |
|---|---|
| 待つ時間と値段の根拠があるか | 自分の `schedule` と `billed_usd` で、前と後を計算する |
| 必須のチェックが壊れないか | paths で動かなくなるワークフローを、必須にしていないか |
| キャッシュのキーが中身から作られているか | 固定のキーだと、依存を変えても古いものが使われる |
| 書いた YAML の意味を確かめたか | 自分の `expand` で組み合わせを数える。include・exclude の結果を、文書の決まりと比べる |

## レビューしよう　`A01-DEVOPS-002-R1`

山田さんの案：`10-devops/02-workflow/review/yamada_ci.md`

- 6つの項目それぞれの問題と、それで起きることを書いてください。根拠には、測った値と自分の関数の結果を使います。
- 直したワークフローの方針（きっかけ・matrix・分け方・キャッシュ・取り消し・必須のチェック・再利用）を書いてください。

## Claudeと答え合わせしよう

```text
A01-DEVOPS-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 待つ時間はいちばん長い道で、値段は時間 × 1 分の値段 × 回数で決まる。使う前に計算できる
    - テストは、測った時間で分ける。名前の順では、長い組が残る
    - キャッシュのキーは、中身のハッシュから。固定のキーは、古い依存を使い続ける
    - paths で動かないワークフローを必須にすると、マージできなくなる。必須は、いつも動く1つのジョブに
    - AI の提案も、自分の計算と文書の決まりで確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `wf["on"]` で KeyError | PyYAML は `on` を True として読む。`load` で直す |
| include の結果が合わない | 元の matrix のキーの値を書きかえる項目は、その組み合わせには足さない。どこにも足せなければ新しい組み合わせ |
| `**/*.md` が `README.md` に当たらない | `**/` は 0 個以上のフォルダ。フォルダがなくても当たる |
| `restore` が、ほかのブランチのキャッシュを返す | 使えるのは、今のブランチと既定のブランチのものだけ |
| `ci_lab.py` のあと、コンテナが残っている | `docker ps -a` で `uitho-ci-` を探して消す |

!!! next "次のレベル"

    次のレッスンでは、CI からクラウドへ、長く使える鍵を持たずにつなぐ方法（OIDC）を、自分で作って確かめます。
