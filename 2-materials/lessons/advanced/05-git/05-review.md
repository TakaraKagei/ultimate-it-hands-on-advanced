---
id: A01-GIT-005
title: 設計レビューと大きなPR（3,000行のプルリクエスト）
level: 上級
area: Git
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  git: "2.54"
  python: "3.14"
sources:
  - title: "Google Engineering Practices：Small CLs"
    url: "https://google.github.io/eng-practices/review/developer/small-cls.html"
  - title: "Google Engineering Practices：What to look for in a code review"
    url: "https://google.github.io/eng-practices/review/reviewer/looking-for.html"
  - title: "GitHub Docs：Customizing how changed files appear on GitHub"
    url: "https://docs.github.com/en/repositories/working-with-files/managing-files/customizing-how-changed-files-appear-on-github"
  - title: "Git ドキュメント：git-diff（-M・-w・--numstat）"
    url: "https://git-scm.com/docs/git-diff"
  - title: "Git ドキュメント：git-check-attr（--source）"
    url: "https://git-scm.com/docs/git-check-attr"
  - title: "Python ドキュメント：ast"
    url: "https://docs.python.org/ja/3/library/ast.html"
---

# 設計レビューと大きなPR（3,000行のプルリクエスト）

## このページでできるようになること

- 大きなプルリクエストの差分を、機械で確かめられる変更（名前の変更・整形・自動で作ったファイル）と、人が読むべき変更に分けて、読む量を見積もれる
- 「整理しただけ」「動きは変わらない」という説明を、影響の範囲・動き・性能・セキュリティの4つの見方で、差分そのものから確かめられる
- 大きな変更を、順に積み重なる小さなプルリクエストに分け、それぞれがテストに通ることを確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/05-review/tools/make_pr.py` | 最初からある。店のアプリのリポジトリと、山田さんの大きなブランチ `yamada/refactor` を `out/shop/` に作る |
| `05-git/05-review/review/pr_description.md` | 最初からある。山田さんのプルリクエストの説明（`A01-GIT-005-R1`で使う） |
| `05-git/05-review/prstats.py` | 自分で作る（`A01-GIT-005-H1`） |
| `05-git/05-review/splitpr.py` | 自分で作る（`A01-GIT-005-H2`） |

## 案件の場面

!!! case "相談　「ほとんど整形なので、ざっと見て承認してください」"

    **山田さんより：**
    コード全体を整理しました。53ファイル、3,000行を超えますが、ほとんど整形です。テストも全部通っています。

    **北村CTOより：**
    3,000行を全部同じ熱量で読むのは無理です。かといって「ざっと見て承認」もできません。どこを読めばよいかを機械で絞り、残りをしっかり読みましょう。次からは、分けて出してもらう形にします。

## まずイメージをつかもう

!!! analogy "例えると"

    厨房に、木箱が山ほど届きました。

    - ほとんどの箱は、同じ粉の袋を並べ替えただけ。袋の封と重さが同じなら、中は開けずに通せる（中身が同じファイル・空白だけの変更）
    - 工場で詰めた箱は、詰め方の記録を確かめれば通せる（自動で作ったファイル）
    - 残った小さな箱2つだけは、ルーペで1つずつ調べる（動きが変わるコード）
    - 次からは、箱の種類ごとに分けて届けてもらう（プルリクエストを分ける）

    **例えが合わないところ：** 粉の袋と違い、コードは「空白だけ」の変更でも意味が変わることがあります（Python の字下げ）。機械で通す決まりにも、確かめが要ります。

![山積みの木箱には、並べ替えただけの粉の袋が入っている。右の人は、ランプの下の小さな箱2つをルーペで調べる。箱には割れ目がある。左の人は山を小さなトレーに分けている](img/review.webp)
<p class="fig-caption">全部を同じように読まない。機械で通せるものを分けて、残りに時間を使う。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| diff | 前と後の違い。行ごとに、足した行と消した行を示す |
| プルリクエスト | 変更を main へ入れる前の、ほかの人が読む場 |
| レビューの観点 | 正しさ・読みやすさ・性能・セキュリティ・テスト |
| 差分の大きさ | 大きいほど、読む人の見落としが増える |
| テスト | 変更のたびに動かし、壊れていないことを確かめる |

### 行の数は、読む量ではない

`git diff --stat` の行の数は、整形・名前の変更・自動で作ったファイルを全部数えます。Git には、それを見分ける道具がそろっています。

| 変更の種類 | 機械での確かめ方 |
|---|---|
| 名前の変更だけ | `git diff -M` で名前の変更を見つけ、古いファイルと新しいファイルの blob の ID が同じか |
| 整形だけ | `git diff -w --ignore-blank-lines` で差がないか。Python は、さらに構文の木（`ast`）が同じか |
| 自動で作ったファイル | `.gitattributes` の `linguist-generated`。GitHub では、この印のファイルは差分で最初は畳まれる |
| 外から呼ばれる関数の形 | 前と後の `def` の引数を比べる。形が変われば、呼んでいる側が全部直っているかを見る |

![3,418行の変更を種類ごとに分けた横棒グラフ。整形だけ2,240行、自動で作ったファイル1,144行、名前の変更だけ0行、テスト12行、コード22行](img/review-kinds.svg)
<p class="fig-caption">じっくり読むのは、3,418行のうち34行。</p>

### 読むときの4つの見方

機械で絞ったあとの行は、1行ずつ読みます。「整理しただけ」という説明は、差分そのもので確かめます。

![レビューの4つの見方として、影響の範囲・動きと互換・性能・セキュリティと、それぞれで確かめることを並べた図](img/review-lenses.svg)
<p class="fig-caption">誰が困るかで考える。</p>

### 分けて出す

大きな変更は、順に積み重なる小さなプルリクエストに分けます。1つめは main に、2つめは1つめのブランチに向けて出します。どれもそれだけでテストが通るようにします。リファクタリング（動きを変えない整理）と、動きを変える変更は、別のプルリクエストにします。

![mainの上に、名前の変更・整形・自動で作ったファイル・注文・ポイントの5つのプルリクエストを順に積み、それぞれのファイル数と行数とテストの結果を示した図](img/review-stack.svg)
<p class="fig-caption">機械で確かめられるものは先に通し、動きの変わるものを小さく分ける。</p>

!!! question "考えてみよう　`A01-GIT-005-Q1`"

    - 「テストが全部通っている」は、「動きが変わらない」の証拠になるでしょうか。テストの側も同じプルリクエストで変わっているときは、どう考えればよいでしょうか。
    - 名前の変更と中身の変更を同じコミットでたくさん行うと、レビューと `git log --follow`・`git blame` にどんな困りごとが起きるでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>積み重ねたプルリクエスト（stacked PR） | 大きな変更を、前のプルリクエストのブランチの上に次を作る形で、小さく順に出すこと |
| <span class="term-star">★</span>影響の範囲 | 変更で動きが変わりうる場所。呼んでいる側・データの形・設定・利用者まで含めて考える |
| ☆linguist-generated | `.gitattributes` に書く印。自動で作ったファイルを表し、GitHub は差分で最初は畳む |
| ☆名前の変更の検出 | `git diff -M`。中身がよく似た「消したファイル」と「足したファイル」の組を、名前の変更とみなす |
| ☆抽象構文木（AST） | プログラムの文の組み立てを木の形で表したもの。空白や書き方の違いは消え、意味の違いが残る |

## 自分で作ろう　`A01-GIT-005-H1`

**作るファイル：** `05-git/05-review/prstats.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/05-review/tools/make_pr.py
touch 05-git/05-review/prstats.py
```

<!-- design:05-git/05-review/prstats.py -->
| 作るもの | すること |
|---|---|
| `FileChange`（dataclass） | `path`（新しい場所。消したファイルは古い場所）・`old_path`（足したファイルは None）・`status`（A・D・M・R）・`kind`・`added`・`deleted` |
| `analyze(repo, base, head)` | `git diff -M --name-status` の各ファイルを分類し、path の順に並べて返す。kind は上から順に、名前の変更で blob が同じ → `rename`、head（消したファイルは base）で `linguist-generated` → `generated`、両方あって `-w --ignore-blank-lines` で差がなく、`.py` なら `ast.dump` も同じ → `format`、`.md`・`.txt`・`.rst` → `docs`、`tests/` の下か `test_` で始まる → `test`、ほか → `code`。行の数は blob どうしの `--numstat`（足しただけ・消しただけのファイルは行の数） |
| `summary(changes)` | `{"files", "total"（全部の行）, "by_kind": {kind: {"files", "lines"}}（kind の名前の順）, "review_lines"（code と test の行）}` |
| `api_changes(repo, base, head, changes)` | code の `.py`（足したファイルは除く）で、いちばん外の、`_` で始まらない関数のうち、形（`名前(引数)`、引数は `ast.unparse`）が変わったか消えたもの。`[(パス, 名前, 前の形, 後の形 か None)]` を並べて返す |
<!-- /design -->

属性は `git check-attr --source=<コミット> linguist-generated -- <パス>` で、そのコミットの `.gitattributes` から読めます。

```bash
python check.py A01-GIT-005-H1
```

## 自分で作ろう　`A01-GIT-005-H2`

**作るファイル：** `05-git/05-review/splitpr.py`（H1 の prstats.py を使う）

<!-- design:05-git/05-review/splitpr.py -->
| 作るもの | すること |
|---|---|
| `module_key(path)` | ファイル名の拡張子を除いた部分。`test_` で始まれば、それを除く（`tests/test_points.py` → `points`） |
| `plan(changes)` | `[(組の名前, [パス])]` を適用する順に。`rename`（status が R の全部）→ `format` → `generated` → `docs` → `code:<module_key>`（code と test を module_key ごとに、名前の順）。どの組もパスは並べ、空の組は入れない |
| `build(repo, base, head, changes, groups, prefix="split/")` | 作業フォルダを使わずに（一時的な索引 `GIT_INDEX_FILE`）、base から組ごとにコミットを積み、`<prefix><番号>-<組の名前（: は ->）>` のブランチを作る。rename の組では、古い場所の中身のまま新しい場所へ動かす。ほかの組では head の中身を置く（消したファイルは消す）。`[(ブランチ, コミット, ツリー, ファイルの数)]` を返す。最後のツリーは head と同じになる |
<!-- /design -->

使うコマンドは次のとおりです（`A01-GIT-001` で作った仕組みと同じ）。

```text
git read-tree <base>
git update-index --add --cacheinfo <mode>,<blob>,<パス>
git update-index --force-remove <パス>
git write-tree
git commit-tree <ツリー> -p <親> -m <メッセージ>
git update-ref refs/heads/<ブランチ> <コミット>
```

```bash
python check.py A01-GIT-005-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace/05-git/05-review/out/shop
git diff --shortstat main yamada/refactor
git diff -w --ignore-blank-lines --stat main yamada/refactor | tail -1
python -c "import sys; sys.path.insert(0, '../..'); import prstats as p, splitpr as s; ch = p.analyze('.', 'main', 'yamada/refactor'); print(p.summary(ch)); print(p.api_changes('.', 'main', 'yamada/refactor', ch)); print([b for b, *_ in s.build('.', 'main', 'yamada/refactor', ch, s.plan(ch))])"
```

| 試したこと | 結果（この教室のパソコン、git 2.54） |
|---|---|
| `git diff --shortstat` | 53ファイル、足した1,708行・消した1,710行（合わせて3,418行） |
| prstats で分類（1.7秒） | 整形だけ 40ファイル・2,240行、自動で作った 1ファイル・1,144行、名前の変更だけ 8ファイル・0行、テスト 2ファイル・12行、コード 2ファイル・22行。じっくり読むのは34行 |
| 外から呼ばれる関数の形 | `shop/orders.py` の `cancel(db, order_id, member_id)` が `cancel(db, order_id)` に変わっている |
| splitpr で分ける | 5つの積み重なるブランチ（名前の変更 → 整形 → 自動で作った → 注文 → ポイント）。どれもテストが通り、最後のツリーは `yamada/refactor` と同じ |
| 落とし穴：Python の行を `if` の外へ出す（字下げだけを変える） | ふつうの差分は1行足して1行消す。`-w` の差分は「差なし」。構文の木を比べると違う |

!!! question "考えてみよう　`A01-GIT-005-Q2`"

    - 字下げだけを変えると、`-w` では差が見えませんでした。「整形だけ」の判定を機械に任せるとき、ほかにどんな落とし穴がありそうですか。どう確かめれば安心できますか。
    - 自動で作ったファイル（カタログの JSON）の1,144行は、読まずに通してよいでしょうか。何を確かめれば通せますか。

!!! info "現場では"

    整形は、フォーマッター（Python なら Black や Ruff など）を CI で動かし、「整形だけ」のプルリクエストは、同じフォーマッターをもう一度かけて差が出ないことで確かめます。自動で作ったファイルは、作り方（スクリプトと入力）をリポジトリに入れ、CI で作り直して一致するかを見ます。
    Google のレビューの手引きでは、100行ほどがほどよい大きさで、1,000行は大きすぎることが多いとしています。行の数より「1つのまとまった変更か」が大事です。

## AIの仕事を確かめよう

```text
このプルリクエスト（git diff の結果を貼る）をレビューして、問題点を挙げてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 整形の行に埋もれた、本当の変更を指摘できているか | prstats の結果（コードとテストの34行）と、AI が挙げた場所を突き合わせる |
| 「〜かもしれない」で終わらず、確かめ方を示しているか | 性能やセキュリティの指摘は、小さなコードで試して確かめる |
| 長い差分の途中を読み落としていないか | 貼った差分が長いと、AI も途中を読み飛ばすことがある。種類ごとに分けて渡す |

## レビューしよう　`A01-GIT-005-R1`

山田さんのプルリクエストの説明は `05-git/05-review/review/pr_description.md` です。差分は `out/shop` で読みます。

```bash
git diff main yamada/refactor -- shop/orders.py shop/points.py tests
```

- 説明には「動きは変わりません」とあります。H1 で絞ったコードとテストの差分を1行ずつ読み、4つの見方（影響の範囲・動きと互換・性能・セキュリティ）で問題を挙げてください。性能とセキュリティの指摘は、小さなコードを書いて確かめてください。
- 山田さんに送るレビューのコメントを書いてください。承認するか、直してもらうか、分けて出し直してもらうかも決めてください。

## Claudeと答え合わせしよう

```text
A01-GIT-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 行の数は読む量ではない。機械で確かめられる変更（名前の変更・整形・自動で作ったファイル）を先に分ける
    - 機械で通す決まりにも落とし穴がある（Python の字下げ）。決まりそのものを確かめる
    - 「動きは変わらない」は、影響の範囲・動き・性能・セキュリティで、差分から確かめる。テストの側も変わっていないかを見る
    - 大きな変更は、積み重なる小さなプルリクエストに分け、整理と動きの変更を混ぜない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 名前の変更が、消したファイルと足したファイルに分かれる | `git diff` に `-M` を付けているか |
| 自動で作ったファイルが code になる | `check-attr` に `--source=<head>` を付けて、head の `.gitattributes` を読んでいるか |
| build のあと、作業フォルダが変わってしまった | ふつうの索引ではなく、`GIT_INDEX_FILE` で一時的な索引を使っているか |
| 最後のツリーが head と違う | rename の組で古い場所を消したか。消したファイル（status D）を消しているか |
| `ast.parse` でエラー | 文法の誤りのある `.py` は、format にせず code として読む |

!!! next "次のレベル"

    これで05章は終わりです。次の07章「データベース」では、実行計画を読み、B木を自分で作り、ロックとデッドロックを試します。このレッスンで見つけた「ループの中の問い合わせ」も、そこで深く扱います。
