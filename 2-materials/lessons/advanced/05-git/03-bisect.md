---
id: A01-GIT-003
title: bisectとブランチ戦略（いつから遅くなった？）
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
  - title: "Git ドキュメント：git-bisect"
    url: "https://git-scm.com/docs/git-bisect"
  - title: "Git ドキュメント：git-merge-base（--fork-point）"
    url: "https://git-scm.com/docs/git-merge-base"
  - title: "Trunk Based Development"
    url: "https://trunkbaseddevelopment.com/"
  - title: "Trunk Based Development：Feature Flags"
    url: "https://trunkbaseddevelopment.com/feature-flags/"
---

# bisectとブランチ戦略（いつから遅くなった？）

## このページでできるようになること

- 「いつから壊れたか」を、履歴を半分ずつ調べる方法（bisect）で、少ない回数で見つけられる
- 枝分かれとマージのある履歴での bisect を自分で作り、`git bisect run` で自動にできる
- 測った値がぶれるときの判定のしかたと、履歴の刻み方（小さなコミット・squash・長いブランチ）が調べやすさに与える影響を、測って説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/03-bisect/tools/make_history.py` | 最初からある。メニュー検索の約8か月分の履歴（198コミット）を `out/history/` に作る。`--squash` で機能ごとにまとめた履歴 |
| `05-git/03-bisect/tools/bench.py` | 最初からある。調べている履歴の検索の速さを測る |
| `05-git/03-bisect/review/yamada_branching.md` | 最初からある（`A01-GIT-003-R1`で調べる） |
| `05-git/03-bisect/mybisect.py` | 自分で作る（`A01-GIT-003-H1`） |
| `05-git/03-bisect/speedcheck.py` | 自分で作る（`A01-GIT-003-H2`） |

## 案件の場面

!!! case "相談　メニューの検索が、いつの間にか遅い"

    **店長より：**
    春の版（v1.0）では一瞬だったメニューの検索が、今の版（v2.0）では、もたつきます。

    **北村CTOより：**
    あいだのコミットは約200個あります。1つずつ見るのではなく、半分ずつ調べて、どのコミットからかを突き止めましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    長いカウンターに、朝から夜までに作ったコーヒーが順に並んでいます。どこかから味が落ちました。

    - 端から1杯ずつ味見するのではなく、真ん中の1杯を味見する。おいしければ「落ちたのは後ろ半分」、まずければ「前半分」
    - これを繰り返すと、200杯でも8回ほどで、最初にまずくなった1杯が分かる
    - 舌が疲れていると、おいしい1杯をまずいと感じてしまう。だから大事な1杯は何度か味見する

    **例えが合わないところ：** Git の履歴は一列とは限らず、枝分かれとマージがあります。また、途中に「味見できない」コミット（動かない版）があっても、飛ばして調べられます。

![長いカウンターにコーヒーのカップが遠くまで並ぶ。1人は列の途中のカップを味見する。もう1人はストップウォッチを持ち、同じカップを何度も確かめている](img/bisect.webp)
<p class="fig-caption">真ん中を味見して、半分を捨てる。ぶれる味見は、何度か確かめる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 二分探索 | 真ん中を 1 回調べると、範囲は半分。1,000 個でも 10 回ほど |
| ログ | git log で、コミットの並びを見る |
| ブランチとマージ | 枝を分けて作業し、あとで 1 つにまとめる |
| 終了コード | 0 は成功。0 以外は失敗。スクリプトの結果を、ほかの道具に伝える |
| 測った値のぶれ | 同じものを測っても、毎回少し違う。何回か測って比べる |

### 半分ずつ調べる

良いと分かっているコミット（v1.0）から、悪いと分かっているコミット（v2.0）までのあいだを調べます。真ん中を調べて良ければ前半を、悪ければ後半を捨てます。1回で候補が半分になるので、N 個のあいだなら約 log₂N 回で終わります。

![一列に並んだ32個のコミットを、真ん中を調べて良いか悪いかで半分に絞ることを5回繰り返し、最初の悪いコミットにたどり着く様子を表した図](img/bisect-halves.svg)
<p class="fig-caption">32個なら5回。197個でも8回ほど。</p>

### 枝分かれのある履歴

マージのある履歴では「真ん中」が一列で決まりません。Git は、候補（悪いコミットの祖先で、良いコミットの祖先でないもの）を、いちばん半分に近く分けるコミットを選びます。あるコミットを調べて良ければ、その祖先は全部良いと分かるからです。

`git bisect start --first-parent` にすると、マージのたびに最初の親だけをたどります。main に入ったマージのどれから悪くなったかが分かり、マージの中は調べません。

### 自動で調べる

`git bisect run <コマンド>` は、各コミットでコマンドを動かし、終了コードで判定します。

| 終了コード | 意味 |
|---|---|
| 0 | 良い |
| 1〜127（125 を除く） | 悪い |
| 125 | 調べられない（飛ばす。Git が近くのコミットを選び直す） |
| それ以外 | bisect を止める |

!!! question "考えてみよう　`A01-GIT-003-Q1`"

    - 197個のコミットのうち、4つは書きかけで検索を読みこめません。この4つを「悪い」と判定すると、bisect はどうなるでしょうか。なぜ 125 で飛ばすのでしょうか。
    - `--first-parent` で探すと、見つかるのは何で、調べる回数はどう変わるでしょうか。どんなときに便利でしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>bisect | 良いコミットと悪いコミットのあいだを半分ずつ調べ、最初の悪いコミットを探すこと |
| <span class="term-star">★</span>トランクベース開発 | みんなが1本のブランチ（trunk）で協力し、長く生きるブランチを作らない進め方。ブランチを作るなら短く |
| <span class="term-star">★</span>squash マージ | ブランチの変更を、1つのコミットにまとめて入れること |
| ☆機能フラグ | 入れたコードの機能を、設定で入れたり切ったりするしくみ。未完成の機能を main に入れたまま隠せる |
| ☆退行 | 前はできていたことが、変更でできなくなる（遅くなる）こと |

## 自分で作ろう　`A01-GIT-003-H1`

**作るファイル：** `05-git/03-bisect/mybisect.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/03-bisect/tools/make_history.py
touch 05-git/03-bisect/mybisect.py
```

<!-- design:05-git/03-bisect/mybisect.py -->
| 作るもの | すること |
|---|---|
| `bisect_linear(n, test)` | 0 は良い・n-1 は悪いと分かっている一列で探す。`test(i)` は `"good"`・`"bad"`・`"skip"`。真ん中は `(lo + hi) // 2`、飛ばしたら mid+1・mid-1・mid+2・mid-2 … の順に、まだ調べていないものを選ぶ。`(候補のリスト, 調べた順のリスト)`。あいだが全部飛ばしたものなら、それら＋悪いものを候補として返す |
| `load_parents(repo)` | `{コミット: [親]}`（`git rev-list --parents --all`） |
| `ancestors(parents, c, first_parent=False)` | c と祖先の集合。first_parent なら最初の親だけをたどる |
| `candidates(parents, goods, bad, first_parent=False)` | bad とその祖先のうち、どの good の祖先でもないもの |
| `midpoint(parents, goods, bad, skip=(), first_parent=False)` | 候補（skip と bad を除く）のうち、「候補の中の祖先の数 a」で `min(a, 候補の数 - a)` がいちばん大きいもの（同じなら ID の小さいもの）。なければ None |
| `bisect_dag(parents, good, bad, test, first_parent=False)` | 候補が1つになるまで midpoint を調べる。`(最初の悪いコミット, 調べた順のリスト)`。飛ばしたものしか残らなければ候補のリスト |
<!-- /design -->

```bash
python check.py A01-GIT-003-H1
```

## 自分で作ろう　`A01-GIT-003-H2`

**作るファイル：** `05-git/03-bisect/speedcheck.py`。`git bisect run` から呼ぶ判定です（`tools/bench.py` の `load_search`・`once` を使ってよい）。

<!-- design:05-git/03-bisect/speedcheck.py -->
| 作るもの | すること |
|---|---|
| `decide(times, threshold, stat="min")` | stat が `"min"` なら最小値、`"median"` なら中央値が threshold（秒）より大きければ `"bad"`、それ以外は `"good"` |
| `main(argv=None, folder=".")` | 引数 `--repeat`（既定 5）・`--threshold`（既定 0.005）・`--stat`（既定 min）。folder の検索を repeat 回測って判定し、終了コード（良い 0・悪い 1）を返す。読みこめなければ 125 |
| `run_bisect(repo, good, bad, script_args=(), env=None)` | `git bisect start bad good` → `git bisect run python speedcheck.py …` → `git bisect reset`。`(最初の悪いコミット, 調べた数, 飛ばした数)`。調べた数は `git bisect log` の `git bisect good/bad/skip` の行の数 |
| ファイルの最後 | `if __name__ == "__main__": sys.exit(main())` |
<!-- /design -->

```bash
python check.py A01-GIT-003-H2
```

## 測ってみよう

```bash title="一般形"
git checkout [-q] タグかコミット   # 作業フォルダを、その時点の中身にする
```

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace/05-git/03-bisect/out/history
git checkout -q v1.0 && python ../../tools/bench.py
git checkout -q v2.0 && python ../../tools/bench.py
git bisect start v2.0 v1.0
git bisect run python ../../speedcheck.py
git bisect reset
UITHO_NOISE=0.3 git bisect start v2.0 v1.0 && UITHO_NOISE=0.3 git bisect run python ../../speedcheck.py --repeat 1; git bisect reset
```

| 試したこと | 結果（この教室のパソコン、git 2.54） |
|---|---|
| 検索の速さ（いちばん速い回） | v1.0 は 0.59ミリ秒、v2.0 は 22.15ミリ秒（約40倍） |
| `git bisect run`（5回の最小値） | 197個のあいだで、8回調べて（うち1回は飛ばした）正しいコミットを見つけた。0.9秒 |
| 自作の bisect_dag | 7回で同じコミット |
| `--first-parent`（自作） | main の36個のマージのうち、5回で「Merge feature/menu-21」。その中を3回で、最初の遅いコミット |
| 測るたびに30%の割合で遅れが入る（20回ずつ） | 1回だけ測る：6回正しい。5回の中央値：14回。5回の最小値：19回 |
| 機能ごとに squash した履歴（37コミット） | 5回で見つかるが、指したのは「7個の変更」を1つにしたコミット（4ファイル） |

![測るたびに30%の割合で遅れが足されるとき、1回だけ測ると20回中6回、5回の中央値では14回、5回の最小値では19回、正しいコミットを見つけた](img/bisect-noise.svg)
<p class="fig-caption">遅れは「足される」だけなので、いちばん速い回が本当の速さに近い。</p>

![小さなコミットとマージの履歴ではbisectが変更1つのコミットを指し、機能ごとにsquashした履歴では機能1つ分のコミットを指すことを比べた図](img/bisect-shape.svg)
<p class="fig-caption">中身は同じでも、履歴の刻み方で、見つかるものの大きさが変わる。</p>

!!! question "考えてみよう　`A01-GIT-003-Q2`"

    - 邪魔が入るとき、1回だけ測る判定では、20回中14回もまちがえました。まちがえたのは「良いコミットを悪い」と判定したときと、その逆の、どちらでしょうか。それで bisect はどこへ行ってしまうでしょうか。
    - 最小値が中央値より強かったのは、この実験の邪魔がどんな形だからでしょうか。最小値が向かない測りもの（例：たまに速くなることがあるもの）では、どうしますか。

!!! info "現場では"

    性能の退行は、CI で毎回同じ測り方（同じデータ・何回か測る）で記録しておくと、bisect をしなくても「どのマージから」が分かります。bisect は、テストで書ける「良い・悪い」があれば、バグにもそのまま使えます。
    ブランチの決まりでは、短いブランチを毎日のように main に入れ、未完成の機能は機能フラグで隠す進め方（トランクベース開発）があります。どの決まりでも「main のすべてのコミットが動く（調べられる）」ことが、あとで調べるときの助けになります。

## AIの仕事を確かめよう

```text
git bisect run で、性能が落ちたコミットを探すスクリプトを書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 終了コード | 読みこめないときに 125 を返すか（1 だと、壊れた版を「遅い」と数える） |
| 測り方 | 1回だけ測っていないか。何回か測り、最小値などで決めているか |
| しきい値 | v1.0 と v2.0 を測ってから決めているか（どちらにも近すぎないか） |
| 後片づけ | 最後に `git bisect reset` を案内しているか |

## レビューしよう　`A01-GIT-003-R1`

山田さんのブランチの決まり（案）：`05-git/03-bisect/review/yamada_branching.md`

- 4つの決まりのうち、bisect（あとで原因を探すこと）に関わるものについて、このレッスンの実験の結果を使って、良いところと困るところを挙げてください。
- 「完成するまで1〜2か月 main に入れない」には、bisect のほかにどんな困りごとがありますか。あなたなら、どんな決まりを提案しますか。

## Claudeと答え合わせしよう

```text
A01-GIT-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 「いつから」は、半分ずつ調べる。約200個でも8回ほど
    - 自動にするときは、終了コード（0・1・125）を正しく返す。調べられない版は飛ばす
    - 測った値がぶれるなら、何回か測り、邪魔の形に合った値（遅れが足されるだけなら最小値）で決める
    - 小さく動くコミットを積むと、あとで原因を細かく探せる。長いブランチと大きな squash は、探す単位を大きくする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| bisect が最初のコミットを指す | 判定のスクリプトがどこでも 1 を返していないか（読みこめない・パスの誤り） |
| 毎回違うコミットを指す | 1回だけ測っていないか。しきい値が良い版と悪い版の真ん中くらいか |
| `bisect_linear` の調べる順がチェックと違う | 真ん中は `(lo + hi) // 2`、飛ばしたあとは mid+1 を先に試しているか |
| `midpoint` がチェックと違う | 祖先の数を「候補の中だけ」で数えているか。c 自身も数えているか |
| 終わったあと、履歴が変なところにいる | `git bisect reset` を忘れていないか |

!!! next "次のレベル"

    次の `A01-GIT-004` では、リリースの事故を防ぐしくみ（ブランチの保護・署名・リリースノートの自動化）を扱います。
