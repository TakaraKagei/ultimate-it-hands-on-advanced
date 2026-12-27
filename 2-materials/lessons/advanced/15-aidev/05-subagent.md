---
id: A01-AIDEV-005
title: Subagentで分ける（大きな調べものを速く、確かに）
level: 上級
area: AI開発
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
sources:
  - title: "Claude Code：Create custom subagents"
    url: "https://code.claude.com/docs/en/sub-agents"
  - title: "Python：concurrent.futures"
    url: "https://docs.python.org/3/library/concurrent.futures.html"
---

# Subagentで分ける（大きな調べものを速く、確かに）

## このページでできるようになること

- 大きな調べものを、偏りなく分けて並べて動かし、失敗した係があっても残りの結果を受け取れる
- Subagent に分けると、メインの会話に積もるものと、全体で使う量がどう変わるかを、測って説明できる
- 係の報告を元のファイルで確かめ、作り話を見つけてやり直させられる。道具をしぼった Subagent の定義を書ける

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `15-aidev/05-subagent/fixtures/logs` | 最初からある。12 のサービスのログ（合わせて約 196 万文字）。昨日の 14 時ごろの障害のもの |
| `15-aidev/05-subagent/tools/mock_worker.py` | 最初からある。Subagent の代わりに動く「調べる係」。本物のモデルは呼ばない |
| `15-aidev/05-subagent/tools/run_compare.py` | 最初からある。1 人で読む・4 つに分ける・確かめる・人数を変える、を比べる |
| `15-aidev/05-subagent/review/yamada_subagent.md` | 最初からある。山田さんの案（`A01-AIDEV-005-R1`で調べる） |
| `15-aidev/05-subagent/orchestrate.py` | 自分で作る（`A01-AIDEV-005-H1`） |
| `15-aidev/05-subagent/crosscheck.py`・`agents/log-investigator.md` | 自分で作る（`A01-AIDEV-005-H2`） |

## 案件の場面

!!! case "相談　障害の原因を、早く確かに知りたい"

    **黒田さんより：**
    昨日の 14 時ごろから、決済が通らなくなりました。ログは 12 のサービスで、合わせて 200 万文字ほどです。原因を調べてください。

    **鈴木さんより：**
    Claude Code に全部読ませたら、途中で会話がいっぱいになって、最初に読んだことを忘れたようでした。

    **山田さんより：**
    Subagent をたくさん動かせば速いですよね。12 人に 1 つずつ任せましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    まとめ役と、調べる係たちです。

    - 係は、それぞれ自分の机で紙の山を読み、短いメモだけをまとめ役に渡す
    - まとめ役の机には、メモしか載らない。だから全体を見渡せる
    - 大事なメモは、別の係が元の紙と見比べてから使う

    **例えが合わないところ：** 人の係は、前の打ち合わせを覚えています。Subagent は毎回まっさらな状態で始まり、渡された説明しか知りません。

![まとめ役のロボットが短いメモだけを受け取り、まわりの4体の助手は、それぞれ紙の山を虫めがねで読む。1体はメモを元の紙と見比べている](img/subagent.webp)
<p class="fig-caption">読む仕事は係に任せ、まとめ役の机はきれいに保つ。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 会話は毎回すべて送る | 読んだものは会話に積もり、そのあとの頼みがずっと重くなる（`A01-AIDEV-001`） |
| 並べて動かす | 待ち時間の長い仕事は、スレッドで並べると速くなる（`concurrent.futures`） |
| 道具をしぼる | AI に渡す道具は、仕事に要るものだけにする（`A01-AIDEV-004`） |
| AI の作り話 | もっともらしい誤りを、自信を持って書くことがある（14 章 AI・機械学習） |

### 公式の説明より

| こと | 説明 |
|---|---|
| Subagent とは | それぞれ自分のコンテキストウィンドウで、専用のシステムプロンプト・道具・権限の規則で動く |
| 何が戻るか | 横道の仕事を自分のコンテキストで行い、要約だけを返す。検索の結果やログで、メインの会話があふれるときに使う |
| 使う量 | Subagent も自分で頼みを送り、メインの会話と同じ使用量の上限に数えられる |
| 定義の場所 | プロジェクトは `.claude/agents/`、自分のすべてのプロジェクトは `~/.claude/agents/`。YAML の frontmatter と、Markdown のシステムプロンプト |
| 必須の項目 | `name` と `description` だけ。`tools` を書かないと、Subagent が使える道具をすべて受けつぐ |
| 任せる決め方 | Claude は `description` を読んで、いつ任せるかを決める。説明は短く保つ（説明そのものがコンテキストを使う） |
| 組みこみの係 | Explore と Plan は、Edit・Write などを使えない。CLAUDE.md なしで始まり、調べものを速く安くする |

!!! question "考えてみよう　`A01-AIDEV-005-Q1`"

    - Subagent に分けると、メインの会話は軽くなります。では、全体で使う量（お金のもと）は減るでしょうか。
    - 1 行を直すだけの小さな修正を、Subagent に任せないほうがよいのはなぜでしょう。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Subagent | 自分のコンテキストで横道の仕事をし、要約だけを返す、別の AI の係 |
| <span class="term-star">★</span>コンテキストの分離 | 読んだものを係の側に置き、メインの会話に積もらせないこと |
| <span class="term-star">★</span>照合（クロスチェック） | 係の主張を、元の資料や別の係で確かめること |
| ☆ファンアウト・ファンイン | 仕事を広げて並べ、結果を 1 つに集めること |
| ☆`description` | Subagent をいつ使うかを、Claude に教える短い説明 |

## 自分で作ろう　`A01-AIDEV-005-H1`

**作るファイル：** `15-aidev/05-subagent/orchestrate.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:15-aidev/05-subagent/orchestrate.py -->
| 作るもの | すること |
|---|---|
| `plan(files, sizes, n)` | 大きいファイルから順に、いちばん軽い仕事へ足す。`{id: "t1", files, size}` のリスト。ファイルより多い仕事は作らない |
| `run_all(tasks, factory, max_workers, timeout)` | `factory(i).run(task)` を並べて動かし、結果を仕事の順に返す。例外と時間切れは `{id, error}` にし、残りは受け取る |
| `brief(result, limit)` | 係の結果を「`file:line 時刻 レベル 本文`」の行にまとめ、`limit` 文字を超えない短い報告にする |
| `accounting(results, briefs)` | 会話に積もる文字数（報告の合計）・係が読んだ合計・失敗した仕事 |
<!-- /design -->

```bash
python check.py A01-AIDEV-005-H1
```

## 自分で作ろう　`A01-AIDEV-005-H2`

**作るファイル：** `15-aidev/05-subagent/crosscheck.py` と `15-aidev/05-subagent/agents/log-investigator.md`

<!-- design:15-aidev/05-subagent/crosscheck.py -->
| 作るもの | すること |
|---|---|
| `verify(claim, root)` | その行に、その時刻と本文があれば `("ok", 行)`。別の行にあれば `("wrong-line", 本当の行)`。どこにもない・フォルダの外なら `("not-found", None)` |
| `crosscheck(claims, root)` | `(採用, 却下)`。行のずれは直して採用し、`fixed_from` に元の行。ないものは `reason` を付けて却下 |
| `timeline(claims, since=None)` | ERROR だけを時刻の順に。`since` より前は除く |
| `redo_ids(tasks, rejected)` | 却下した主張のファイルを受け持っていた仕事の id |
| `agents/log-investigator.md` | Claude Code の Subagent の定義。`name`・`description`（いつ使うか）・`tools` は `Read`・`Grep`・`Glob` だけ。本文に「ファイル名と行番号を付けて返す」 |
<!-- /design -->

```bash
python check.py A01-AIDEV-005-H2
python 15-aidev/05-subagent/tools/run_compare.py
```

`mock_worker.py` は、読んだ文字数に合わせて待つことで、モデルの考える時間の代わりにしています。秒数は本物とは違いますが、並べたときの伸び方と、文字数は本物と同じ考え方です。

## 自分の Claude Code で使ってみよう

`agents/log-investigator.md` を、自分のプロジェクトの `.claude/agents/` に写します。Claude Code で「log-investigator で `fixtures/logs` の 14 時ごろの ERROR を調べて」と頼み、返ってきた要約に行番号が付いているかを確かめます。

## 測ってみよう

![1人で全部読むと、約196万文字がメインの会話に積もった。4つのSubagentに分けると、会話に戻るのは短い報告の数百文字だけ。ただし係が読んだ合計は同じ](img/sub-context.svg)
<p class="fig-caption">軽くなるのはメインの会話。読む量そのものは減らない。</p>

![係の人数を1、2、4、6、12と増やすと、時間は4.84秒から0.67秒に縮んだ。縮み方はだんだん小さくなり、頼みの回数の合計は13回から24回に増えた](img/sub-n.svg)
<p class="fig-caption">人数を増やすほど、係が最初に状況をつかむぶんの頼みが増える。</p>

![確かめないと、係の作り話のネットワーク障害が最初のERRORに見えた。元の行と照らして却下し、その仕事をやり直すと、14時0分12秒のDB接続の枯渇と、その12秒前のデプロイが見つかった](img/sub-check.svg)
<p class="fig-caption">報告は、元の行と照らしてから使う。</p>

- 1 人で読むと、196 万文字がそのまま会話に積もった。4 つの Subagent に分けると、会話に戻ったのは 786 文字だった。係が読んだ合計は同じ 196 万文字で、読む量は減っていない
- 時間は 4.83 秒から 1.42 秒になった。12 人にすると 0.67 秒だが、頼みの回数の合計は 13 回から 24 回に増えた
- payments のログを受け持った係は、ファイルにない「network outage」を報告した。確かめずに時刻で並べると、これが 13:50 からの最初の ERROR に見えた
- 元の行と照らすと、その主張は却下された。却下しただけでは、その係が書かなかった本当の行は戻らない。仕事 `t1` を別の係にやり直させて、初めて見つかった
- やり直した結果、最初の ERROR は 14:00:12 の `db pool exhausted`。その 12 秒前に、タイムアウトで 3 回やり直す変更が入っていた

!!! question "考えてみよう　`A01-AIDEV-005-Q2`"

    - 照らし合わせで却下するだけでは足りず、やり直しが要ったのはなぜでしょう。
    - 照らし合わせでは見つけられない誤りは、どんなものでしょう。それは、どうやって確かめますか。

!!! info "現場では"

    調べもの（読むだけ）は、道具をしぼった Subagent に並べて任せ、直す仕事はメインの会話か、1 人の係にまとめます。同じファイルを複数の係が同時に直すと、ぶつかります。分けたいときは、worktree で作業場所を分けます。
    報告書に載せる事実は、必ず元のログの行に戻って確かめます。AI の要約は、調べる順番を決める手がかりです。

## AIの仕事を確かめよう

```text
このログを Subagent で手分けして調べて、原因を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 分け方 | 仕事の大きさがそろっているか。人数を増やしすぎていないか |
| 係の道具 | 調べる係に、Edit や Bash を渡していないか |
| 報告の形 | `file:line` が付いた短い要約か。ログの全文を返していないか |
| 照らし合わせ | 原因とされた行を、自分で開いて確かめたか |
| 抜け | 失敗した係・却下した係の仕事を、やり直したか |

## レビューしよう　`A01-AIDEV-005-R1`

山田さんの案：`15-aidev/05-subagent/review/yamada_subagent.md`

- 9 つの項目のそれぞれで、何が問題かを、公式の説明と、自分の `orchestrate.py`・`crosscheck.py`・`run_compare.py` の結果で説明してください。
- 直した Subagent の定義を書いてください。

## Claudeと答え合わせしよう

```text
A01-AIDEV-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - Subagent は、読む仕事を自分のコンテキストで行い、要約だけを返す。メインの会話は軽くなるが、全体で読む量は減らない
    - 人数を増やすほど速くなるが、伸びは小さくなり、最初に状況をつかむ頼みが増える
    - 係の報告には `file:line` を付けさせ、元の行と照らす。作り話は却下し、その仕事をやり直す
    - 調べる係は道具をしぼる。`tools` を書かないと、使える道具をすべて受けつぐ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 分けても速くならない | 並べて動かしているか（1 つずつ待っていないか）。いちばん重い仕事に偏っていないか |
| 1 人の失敗で全部止まる | 例外を仕事ごとに受け止めているか |
| 照らし合わせで本当の行まで却下される | 行の形（時刻・レベル・サービス名の区切り）を、元のログと同じに読んでいるか |
| Subagent が使われない | `description` に、いつ使うかが書いてあるか |

!!! next "次のレベル"

    次の `A01-AIDEV-006` では、ここまで作った規則・Hooks・Subagent・MCP サーバーを、Plugin と管理者の設定でチームに配ります。
