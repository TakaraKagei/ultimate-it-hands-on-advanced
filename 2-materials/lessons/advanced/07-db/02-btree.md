---
id: A01-DB-002
title: B木を作る（索引とは何か）
level: 上級
area: データベース
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  postgresql: "18.7"
  python: "3.14"
sources:
  - title: "PostgreSQL 18 文書：B-Tree Indexes（Implementation）"
    url: "https://www.postgresql.org/docs/18/btree.html"
  - title: "PostgreSQL 18 文書：pageinspect"
    url: "https://www.postgresql.org/docs/18/pageinspect.html"
  - title: "PostgreSQL 18 文書：pgstattuple（pgstatindex）"
    url: "https://www.postgresql.org/docs/18/pgstattuple.html"
  - title: "PostgreSQL 18 文書：UUID Functions（uuidv7）"
    url: "https://www.postgresql.org/docs/18/functions-uuid.html"
  - title: "PostgreSQL 18 文書：CREATE INDEX（fillfactor）"
    url: "https://www.postgresql.org/docs/18/sql-createindex.html"
  - title: "PostgreSQL 18 文書：REINDEX"
    url: "https://www.postgresql.org/docs/18/sql-reindex.html"
  - title: "Comer, The Ubiquitous B-Tree (ACM Computing Surveys, 1979)"
    url: "https://doi.org/10.1145/356770.356776"
---

# B木を作る（索引とは何か）

## このページでできるようになること

- B+木（データベースの索引の形）の検索・挿入・分割を自分で書き、高さと読む節の数を説明できる
- 範囲の検索が、葉のつながりをたどって速く終わる理由を、読んだ節の数で示せる
- 入れる順（連番・でたらめ）や更新が、索引の大きさと詰まり具合をどう変えるかを、PostgreSQL の本物で測れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `07-db/02-btree/tools/show_tree.py` | 最初からある。自分の btree.py の木を段ごとに表示する |
| `07-db/02-btree/tools/pg_keys.py` | 最初からある。PostgreSQL の索引の段の数・大きさ・詰まり具合を測る |
| `07-db/02-btree/review/yamada_note.md` | 最初からある（`A01-DB-002-R1`で調べる） |
| `07-db/02-btree/btree.py` | 自分で作る（`A01-DB-002-H1`） |
| `07-db/02-btree/fill.py` | 自分で作る（`A01-DB-002-H2`） |

## 案件の場面

!!! case "相談　会員の主キーを、どう決める？"

    **北村CTOより：**
    新しい会員アプリの表を設計します。山田さんが索引について調べてくれましたが、「100万件で20段」「主キーはでたらめな UUID でも同じ」など、気になる点があります。
    索引の中身を自分で作って、確かめてから決めましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    大きな図書室の、カードの引き出しです。

    - いちばん上の引き出しには「あ〜か は左、さ〜な は真ん中…」と行き先だけが書いてある（内側の節）
    - いちばん下の引き出しに、本当のカード（鍵と行の場所）が並ぶ。下の引き出しどうしは、ひもで右どなりとつながる（葉）
    - 引き出しがいっぱいになったら、2つに分け、上の引き出しに行き先を1枚足す（分割）

    **例えが合わないところ：** 図書室の引き出しは数十枚ですが、PostgreSQL の1ページ（8KB）には数百個の鍵が入ります。だから段の数は、思うよりずっと少なくなります。

![上の段の引き出しは1つ。中の段は3つ。下の段にはたくさん並ぶ。はしごの上の人はカードを持つ。赤い点線は、上の段から下の段の1つへ続く。左の人は、あふれた引き出しのカードを分けている](img/btree.webp)
<p class="fig-caption">上から行き先をたどり、下の段で探す。あふれたら分ける。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 索引 | 本のさくいんのように、行の場所をすばやく引く仕組み |
| 二分探索 | 真ん中を 1 回見ると、範囲は半分になる |
| ページ | 読み書きの単位は、決まった大きさのページ（PostgreSQL なら 8 KiB） |
| ディスクとメモリ | ディスクから読むのは、メモリより何けたも遅い |
| 木の高さ | 根から葉までの段の数。1 段で何百にも分かれれば、木はとても低い |

### B+木の形

B+木は、1つの節に多くの鍵を持つ木です。データベースの索引の多くはこの形です。

- 内側の節：鍵 k 個と、子 k＋1 個。鍵は「ここより小さいものは左の子へ」という道しるべ
- 葉：鍵と値（行の場所）。右どなりの葉へのつながりを持つ
- どの葉も、根から同じ段の数のところにある。だから、どの鍵を探しても読む節の数は同じ（高さ）

1つの節に入る鍵が多いほど、木は低くなります。鍵が平均 f 個の子に分かれるなら、高さはおよそ log_f(件数) です。

![鍵30個を入れたB+木を段ごとに描いた図。高さは3で、いちばん下の葉は左から右へ矢印でつながる](img/btree-shape.svg)
<p class="fig-caption">根から葉まで、どの道も同じ長さ。</p>

### 分割

葉があふれたら、半分に分け、右の葉の最初の鍵を親に写します。親があふれたら、真ん中の鍵を親の親へ動かします。根が分かれたときだけ、木は1段高くなります。木は下に伸びるのではなく、上に伸びます。

![葉が5個であふれると2個と3個に分け、右の最初の鍵3を親に写す様子と、内側の節があふれると真ん中の鍵7を親へ動かす様子を並べた図](img/btree-split.svg)
<p class="fig-caption">葉は写す、内側は動かす。</p>

!!! question "考えてみよう　`A01-DB-002-Q1`"

    - 二分木（1つの節に鍵1つ）と比べて、B+木が1つの節にたくさんの鍵を持つのはなぜでしょうか。ディスクやメモリの「ページ」という単位と結びつけて考えてください。
    - 葉が右どなりとつながっていないと、範囲の検索（1週間の注文）はどう遅くなるでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>B+木 | 1つの節に多くの鍵を持ち、値は葉だけに置き、葉どうしを横につないだ木。データベースの索引の基本の形 |
| <span class="term-star">★</span>分割（ページの分割） | 節があふれたとき2つに分け、親に道しるべの鍵を足すこと |
| <span class="term-star">★</span>詰まり具合（フィルファクタ） | ページの中で、鍵が使っている割合。低いと、同じ件数でもページが増え、索引が大きくなる |
| ☆高さ | 根から葉までの段の数。1回の検索で読む節の数 |
| ☆UUID v7 | 先頭に時刻を入れた UUID。作った順にほぼ並ぶ。PostgreSQL 18 には `uuidv7()` がある |
| ☆REINDEX | 索引を作り直すこと。すき間の増えた索引を小さくできる |

## 自分で作ろう　`A01-DB-002-H1`

**作るファイル：** `07-db/02-btree/btree.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 07-db/02-btree/btree.py
```

<!-- design:07-db/02-btree/btree.py -->
| 作るもの | すること |
|---|---|
| `Node(leaf)` | `leaf`・`keys`・`values`（葉だけ）・`children`（内側だけ、鍵の数＋1）・`next`（葉だけ、右どなり） |
| `BPlusTree(max_keys=4)` | `max_keys` が 3 より小さければ ValueError。`root`（最初は空の葉）・`reads`・`splits`（分けた回数） |
| `find_leaf(key)` | 根から、`bisect_right(節の鍵, key)` 番目の子をたどって葉を返す。読んだ節ごとに reads に 1 足す |
| `get(key)`・`insert(key, value)` | 値か None／同じ鍵なら値を上書き。葉の鍵が max_keys を超えたら分ける |
| 葉の分けかた | p ＝ `self.split_point(鍵の数, at_end)`。左に `keys[:p]`、新しい右の葉に `keys[p:]`（値も同じ）、右の葉を next でつなぐ。右の最初の鍵を親に入れる。at_end は「いちばん右の葉の、最後の位置に入れた」 |
| `split_point(n, at_end)` | `n // 2` を返す（H2 で上書きする） |
| 内側の節の分けかた | p ＝ 鍵の数 // 2。左に `keys[:p]`、`keys[p]` は親へ、右に `keys[p+1:]`。子も合わせて分ける。根を分けたら新しい根を作る。分けるたびに splits に 1 足す |
| `range(lo, hi)` | lo 以上 hi 未満の `(鍵, 値)` を小さい順に。find_leaf(lo) から、葉の next をたどる（たどった葉も reads に数える） |
| `height()`・`leaves()`・`len()` | 段の数（葉だけなら 1）／左の葉から順に、葉ごとの鍵のリスト／鍵の数 |
| `check()` | 節の中の鍵が並ぶ・max_keys 以下・道しるべの範囲に入る・子の数が鍵の数＋1・葉の深さがそろう・葉を右へたどると並ぶ。破れていれば AssertionError |
<!-- /design -->

```bash
python 07-db/02-btree/tools/show_tree.py 30 4 random
python check.py A01-DB-002-H1
```

## 自分で作ろう　`A01-DB-002-H2`

**作るファイル：** `07-db/02-btree/fill.py`（H1 の btree.py を使う）

<!-- design:07-db/02-btree/fill.py -->
| 作るもの | すること |
|---|---|
| `RightHeavyTree(BPlusTree)` | split_point を上書き：at_end なら `n - 1`（左の葉を満杯のまま残し、右に1個）、そうでなければ `n // 2` |
| `utilization(tree)` | 葉の鍵の数の合計 ÷（葉の数 × max_keys） |
| `orders(n, seed=0)` | `{"sequential": 0〜n−1, "random": それを random.Random(seed) で混ぜたもの, "reverse": n−1〜0}` |
| `build(keys, max_keys, cls=BPlusTree)` | 順に入れた木（値は None） |
| `lru_misses(keys, max_keys, cache_pages, cls=BPlusTree)` | 鍵を順に入れる。入れる前に find_leaf で入る葉を探し、最近使った葉を cache_pages 枚まで覚える（あふれたら、いちばん長く使っていない葉を忘れる）。覚えていない葉なら「読みこみ」1回。`(読みこみの回数, 木)` を返す |
<!-- /design -->

```bash
python check.py A01-DB-002-H2
```

## 測ってみよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python -c "import sys, random; sys.path.insert(0, '07-db/02-btree'); from btree import BPlusTree; ks = list(range(1000000)); random.shuffle(ks); t = BPlusTree(256); [t.insert(k, None) for k in ks]; t.reads = 0; t.get(123456); print(t.height(), t.reads)"
python 07-db/02-btree/tools/pg_keys.py
```

| 試したこと | 結果（教室のパソコン。自作は Python 3.14、本物は PostgreSQL 18.7） |
|---|---|
| 自作で 100万件：1つの節の鍵 4・16・64・256 個 | 高さ 11・6・4・3。1回の検索で読む節の数も同じ（log2(100万) は 19.9） |
| 自作で 1,000件の範囲を取り出す（鍵 64個、高さ 4） | 読んだ節は 25。1件ずつ根から探すと 4,000 |
| 自作で 10万件：順番に入れる／右に寄せて分ける／混ぜた順／逆の順 | 葉の詰まり具合 50%／100%／70%／52% |
| 自作で 20万件、覚えておける葉 100枚：順番／混ぜた順 | 1件あたりの読みこみ 0.031 回／0.89 回 |
| PostgreSQL で 100万行の主キー：連番 bigint／UUID v7／UUID v4 | どれも 3段。21.4 MB・詰まり 90%・0.51秒／30.1 MB・90%・0.96秒／38.4 MB・71%・1.34秒 |
| PostgreSQL で 50万行を全部更新（索引のない列だけ）→ VACUUM → REINDEX | 主キーの索引 10.7 MB → 21.4 MB → 21.4 MB（詰まり 45%）→ 10.7 MB |

![2つのグラフ。左：入れる順ごとの葉の詰まり具合（自作の順番50%・自作の混ぜた順70%・PostgreSQLの連番90%）。右：全部を更新した主キーの索引の大きさ。2倍に増え、REINDEXで戻る](img/btree-fill.svg)
<p class="fig-caption">でたらめな順で入れると、すき間だらけになる。すき間は VACUUM では埋まらない。</p>

!!! question "考えてみよう　`A01-DB-002-Q2`"

    - 順番に入れると、自作の木は詰まり具合が 50% になりました。PostgreSQL の連番は 90% でした。PostgreSQL は、いちばん右のページを分けるときに何をしていると考えられますか。逆の順（大きいほうから）に入れると、どうなるでしょうか。
    - 混ぜた順に入れると、覚えておける葉が 100枚のとき、ほとんど毎回「読みこみ」が起きました。索引がメモリより大きいデータベースで、でたらめな主キー（UUID v4）を使うと何が起きるでしょうか。

!!! info "現場では"

    主キーには、連番（`bigint generated always as identity`）か、作った順に並ぶ UUID（v7 など）がよく使われます。外に見せる番号を推測されたくないときは、内側の主キーとは別に、でたらめな値の列を持つ方法もあります。
    更新の多い表では、索引のすき間（膨らみ）を `pgstatindex` などで見張り、大きくなりすぎたら `REINDEX INDEX CONCURRENTLY` で、書きこみを止めずに作り直します。

## AIの仕事を確かめよう

```text
B木の挿入と分割を Python で書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 葉の分割と内側の節の分割を区別しているか | 葉は右の最初の鍵を「写す」、内側は真ん中の鍵を「動かす」。check() で決まりを確かめる |
| 葉が右どなりとつながっているか | range で、読んだ節の数が「高さ＋葉の枚数」ほどか |
| 大きな入力で壊れないか | 混ぜた順の数千件と、順番・逆の順で入れて check() を通す（小さな例だけで「動いた」としない） |

## レビューしよう　`A01-DB-002-R1`

山田さんのメモ：`07-db/02-btree/review/yamada_note.md`

- 5つの主張それぞれについて、正しいか・どこが違うかを、このレッスンで測った数字を使って説明してください。
- 会員の主キーの決め方を、理由と一緒に提案してください。

## Claudeと答え合わせしよう

```text
A01-DB-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - B+木は、1つの節に多くの鍵を持つので低い。100万件でも、本物の索引は 3段
    - どの鍵も、根から葉まで同じ段の数で見つかる。範囲は葉のつながりをたどる
    - 入れる順で、詰まり具合と読みこみが変わる。作った順に並ぶ鍵は、索引にやさしい
    - 更新や削除でできたすき間は、VACUUM では縮まない。見張って、必要なら作り直す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 葉の鍵が親にない | 葉を分けたら、右の最初の鍵を親に「写す」（葉にも残す） |
| 内側の節で鍵が重なる | 内側を分けたら、真ん中の鍵は親へ「動かす」（子には残さない） |
| 範囲の結果が途中で切れる | 葉を分けたとき、`right.next = node.next`、`node.next = right` の順でつないだか |
| 同じ鍵が2つ入る | 入れる前に、葉に同じ鍵があるかを確かめて上書きしているか |
| at_end がいつも False | 「next が None の葉」かつ「入れた位置が最後」で判定しているか |

!!! next "次のレベル"

    次の `A01-DB-003` では、SQL のウィンドウ関数と WITH を使い、前日比や順位を1つの問い合わせで出します。
