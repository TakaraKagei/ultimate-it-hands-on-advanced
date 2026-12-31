---
id: A01-GIT-001
title: Gitの中身（コミットとは何か）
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
  - title: "Pro Git：Git Objects"
    url: "https://git-scm.com/book/en/v2/Git-Internals-Git-Objects"
  - title: "Pro Git：Packfiles"
    url: "https://git-scm.com/book/en/v2/Git-Internals-Packfiles"
  - title: "Git ドキュメント：git-gc"
    url: "https://git-scm.com/docs/git-gc"
  - title: "Git ドキュメント：git-init（--object-format）"
    url: "https://git-scm.com/docs/git-init"
  - title: "Git ドキュメント：git-commit-tree"
    url: "https://git-scm.com/docs/git-commit-tree"
  - title: "Git ドキュメント：git-merge-base"
    url: "https://git-scm.com/docs/git-merge-base"
---

# Gitの中身（コミットとは何か）

## このページでできるようになること

- ブロブ・ツリー・コミットのオブジェクトと参照を自分で書き、本物の git と同じ ID になることを確かめられる
- コミットが「差分」ではなく「その時点の全体」を指していること、パックで小さくなることを、測って説明できる
- ブランチを消しても中身がすぐには消えない理由を、参照と reflog で説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `05-git/01-internals/sample/` | 最初からある。コミットする小さなプロジェクト（ファイル7個） |
| `05-git/01-internals/tools/compare_with_git.py` | 最初からある。同じフォルダを本物の git とあなたの minigit でコミットして比べる |
| `05-git/01-internals/tools/show_object.py` | 最初からある。オブジェクトのファイルをほどいて見せる |
| `05-git/01-internals/review/yamada_note.md` | 最初からある（`A01-GIT-001-R1`で調べる） |
| `05-git/01-internals/minigit.py` | 自分で作る（`A01-GIT-001-H1`・`H2`） |

## 案件の場面

!!! case "相談　Git は差分を保存する？"

    **山田さんより：**
    店の売上のデータを、毎晩 Git にコミットしてバックアップすることにしました。Git は差分だけを保存するので、ほとんど増えないはずです。間違えてコミットしても、ブランチを消せばすぐ消えます。

    **北村CTOより：**
    その3つ、本当でしょうか。Git の中身を自分で作って確かめてから決めましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    店の倉庫で、びんのふたに「中身から作った指紋」の印を押します。

    - 中身が同じ豆なら、印も同じ。だから、びんは1つで足りる（同じ中身は1回だけ保存する）
    - 棚の写真（その日の棚全体）にも、写っているびんの印から作った印を押す。どれか1つのびんが変わると、写真の印も変わる
    - 写真のカードには、前の日のカードの印を書いておく。これがつながって、履歴になる
    - 「いちばん新しいカード」に付けた札（ブランチ）は、付けかえられる。札を外しても、カードそのものはしばらく残る

    **例えが合わないところ：** 本物の指紋と違い、Git の印（ハッシュ）は、中身が1バイトでも違えば、まったく違う値になります。また、写真は毎回「棚全体」を撮るのに、あとでまとめて小さくする（パック）しくみがあります。

![店の棚のびんは、ふたに中身から作った指紋のような印がある。中身が同じ豆は、びん1つにまとめてある。左の板では、写真の札が古い札へ線でつながる。右の人は、ふたの印を虫めがねで確かめている](img/internals.webp)
<p class="fig-caption">中身から作った印で呼ぶので、同じ中身は1つ。カードは前のカードを指して、履歴になる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| コミット | ファイルの状態を記録した 1 つの点。メッセージと作った人が付く |
| ブランチ | コミットに付けた名前。新しいコミットを作ると、前へ進む |
| ハッシュ | 中身から計算する決まった長さの値。中身が 1 文字でも違えば、まったく違う値になる |
| add と commit | add は、次のコミットに入れるものを選ぶ。commit が記録する |
| 圧縮 | 同じ並びがくり返すデータは、小さくまとめられる |

### 4種類のオブジェクトと参照

Git のリポジトリの中身は、`.git/objects` にあるオブジェクトと、`.git/refs` にある参照でできています。

| もの | 中身 | 例 |
|---|---|---|
| ブロブ | ファイルの中身だけ（名前も、実行できるかも入らない） | `coffee,450\n…` |
| ツリー | フォルダ1つ分：「mode 名前\0 ID（20バイト）」の並び | `100644 menu.txt`・`100755 run.sh`・`40000 src` |
| コミット | ツリーの ID・親のコミットの ID・作者・時刻・メッセージ | `tree 30276f3…` `parent …` |
| タグ（注釈付き） | 指す先の ID・名前・メッセージ | この教材では使わない |
| 参照 | ID を書いた小さなテキストファイル | `.git/refs/heads/main`、`.git/HEAD` は `ref: refs/heads/main` |

オブジェクトの ID は「`種類 大きさ\0`＋中身」のハッシュ（ふつうは SHA-1、SHA-256 も選べる）です。ファイルは zlib で縮めて、`objects/ID の先頭2文字/残り38文字` に置きます。

![ブランチの参照がコミットをさし、コミットがツリーを、ツリーがブロブと下のツリーをさす様子と、中身が同じ2つのファイルが1つのブロブを共有する様子を表した図](img/git-objects.svg)
<p class="fig-caption">参照 → コミット → ツリー → ブロブ。同じ中身のファイルは、同じブロブを指す。</p>

![src/util.pyを1文字変えると、そのブロブ、srcのツリー、一番上のツリー、コミットのIDが順に変わり、ほかのファイルとフォルダは同じIDのまま使い回される様子を表した図](img/git-chain.svg)
<p class="fig-caption">ID が中身から決まるので、変えたところから上へ ID が変わる。コミットの ID が同じなら、全体が同じ。</p>

!!! question "考えてみよう　`A01-GIT-001-Q1`"

    - `sample/` にはファイルが7個、フォルダが3つあります（`menu.txt` と `src/menu-copy.txt` は中身が同じ）。コミットすると、オブジェクトは全部でいくつできるでしょうか。種類ごとに予想してください。
    - そのあと `src/util.py` を1文字だけ変えてコミットすると、新しく増えるオブジェクトはいくつでしょうか。
    - 空のフォルダを Git で追跡できないのはなぜでしょうか。オブジェクトの形から説明してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>オブジェクト | Git が中身を保存する単位。ブロブ・ツリー・コミット・タグ。中身のハッシュが ID になる |
| <span class="term-star">★</span>コミット | ツリー（その時点の全体）・親・作者・時刻・メッセージを書いたオブジェクト |
| <span class="term-star">★</span>参照 | コミットの ID を書いた名札。ブランチ・タグ・HEAD |
| ☆ブロブ | ファイルの中身だけのオブジェクト |
| ☆ツリー | フォルダ1つ分の、名前・mode・ID の並び |
| ☆パックファイル | たくさんのオブジェクトを1つにまとめ、似たものを差分で持つファイル。`git gc` などで作る |
| ☆reflog | 参照がどこを指してきたかの記録。消したブランチの先も、しばらくここから戻せる |
| ☆マージベース | 2つのコミットのいちばん近い共通の祖先。3方向のマージの基準になる |

## 自分で作ろう　`A01-GIT-001-H1`

**作るファイル：** `05-git/01-internals/minigit.py`（作業フォルダ`1-workspace`の中）。git のコマンドを使わず、オブジェクトと参照を自分で書きます。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 05-git/01-internals/minigit.py
```

<!-- design:05-git/01-internals/minigit.py -->
| 作るもの | すること |
|---|---|
| `object_id(kind, data, algo="sha1")` | `f"{kind} {len(data)}\0"` を前につけた data のハッシュ（16進の文字列）。algo は `hashlib.new` に渡す |
| `init(repo)` | `repo/.git/objects`・`refs/heads`・`refs/tags` を作り、`HEAD` がなければ `ref: refs/heads/main\n` を書く |
| `write_object(repo, kind, data)` | 見出しと中身を zlib で縮めて `objects/先頭2文字/残り38文字` に書き、ID を返す。もうあれば書かない |
| `read_object(repo, oid)` | `(kind, data)`。見出しの大きさと中身の長さが違えば `ValueError` |
| `write_tree(repo, folder, ignore=(".git",))` | フォルダの中身をブロブとツリーにして、ツリーの ID を返す。mode は `100644`（実行できるなら `100755`）、フォルダは `40000`。名前のバイト列で並べる（フォルダは名前の後ろに `/` があるものとして比べる）。ファイルが1つもないフォルダは入れず、None を返す |
| `commit(repo, tree, parents, message, author="Komorebi <dev@example.com>", when=(1798178400, "+0900"))` | `tree`・`parent`（親ごとに1行）・`author`・`committer`（どちらも author と when）・空の行・message・改行、のコミットを書く |
| `update_ref(repo, ref, oid)`・`head_commit(repo)` | `.git/<ref>` に ID を書く／HEAD がたどる先のコミットの ID（まだなければ None） |
<!-- /design -->

できたら、本物の git と比べます。ID が1文字でも違えば、どこかの形が違います。

```bash
python 05-git/01-internals/tools/compare_with_git.py
python check.py A01-GIT-001-H1
```

## 自分で作ろう　`A01-GIT-001-H2`

**同じファイル** `minigit.py` に、履歴を読む関数を足します。チェックでは、本物の git で作った履歴（枝分かれとマージがある）を読みます。

<!-- design:05-git/01-internals/minigit.py -->
| 作るもの | すること |
|---|---|
| `parse_commit(data)` | `{"tree", "parents"（リスト）, "author", "committer", "message"（最後の改行なし）}` |
| `ls_tree(repo, oid)` | `[(mode, "tree" か "blob", ID, 名前)]`。mode はオブジェクトに書いてあるとおり（フォルダは `40000`）。ツリーでなければ `ValueError` |
| `walk(repo, tree, prefix="")` | ツリーの中の全部のファイル：`{"src/app.py": (mode, ブロブの ID)}` |
| `log(repo, start)` | 最初の親だけをたどったコミットの ID のリスト（新しい順） |
| `diff_trees(repo, a, b)` | a から b への変化 `[("A" か "D" か "M", パス)]` をパスの順に。a・b はコミットでもツリーでもよい |
| `ancestors(repo, c)`・`merge_base(repo, a, b)` | c とその祖先全部の集合／共通の祖先のうち、ほかの共通の祖先の祖先でないもの（ID の名前順のリスト） |
<!-- /design -->

```bash
python check.py A01-GIT-001-H2
```

## 測ってみよう

```bash title="一般形"
mktemp -d                 # 一時フォルダを作って、その場所を表示する
```

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python 05-git/01-internals/tools/compare_with_git.py
T=$(mktemp -d) && cp -R 05-git/01-internals/sample/. "$T"      # 一時フォルダに写して、本物の git でコミット
git -C "$T" init -q && git -C "$T" add -A && git -C "$T" commit -qm "最初のメニュー"
python 05-git/01-internals/tools/show_object.py "$T" "$(git -C "$T" rev-parse HEAD)"
python 05-git/01-internals/tools/show_object.py "$T" "$(git -C "$T" rev-parse 'HEAD^{tree}')"
```

毎日のデータを10日コミットする実験は、次の手順で自分でも試せます（一時フォルダで）。

```bash title="一般形"
git count-objects -v      # オブジェクトの数と大きさを表示する
git gc [-q]               # ばらばらのオブジェクトを、パックにまとめる
```

```bash
cd "$(mktemp -d)" && git init -q
for d in 1 2 3; do      # 5万行のうち、毎日500行（1%）だけ変える
  python3 -c "import random as r; g=r.Random(0); rows=[f'{i},{g.randint(1,5)}' for i in range(50000)]; h=r.Random($d); [rows.__setitem__(h.randrange(50000), f'changed,{$d}') for _ in range(500)]; print('\n'.join(rows))" > sales.csv
  git add sales.csv && git commit -qm "day $d"
done
git count-objects -v      # size：ばらばらのオブジェクトの KiB
git gc -q && git count-objects -v      # size-pack：パックの KiB
```

| 試したこと | 結果（この教室のパソコン、git 2.54） |
|---|---|
| sample を minigit と本物の git でコミット | ツリーもコミットも同じ ID。本物の `git fsck --strict` も `git log` も、自作のリポジトリを読めた |
| sample のオブジェクトの数 | ファイル7個から、オブジェクト11個 |
| 同じツリーを、1秒ずらしてコミット | ID が違う（時刻もコミットの中身）。時刻・親・メッセージまで同じなら、同じ ID |
| SHA-256 のリポジトリ（`git init --object-format=sha256`） | `menu.txt` の ID は64文字。自作の `object_id(..., "sha256")` と同じ |
| 1.5MB の CSV を毎日1%ずつ変えて10日コミット | gc の前は 4,840KiB（オブジェクト30個）、gc のあとはパック 426KiB |
| ブランチを消したあと、そのコミット | まだある。reflog に残る。`git gc --prune=now` のあとも残り、reflog を期限切れにしてから gc すると消えた |
| 自作の log・merge_base・diff_trees | 本物の `git log --first-parent`・`git merge-base`・`git diff --name-status` と同じ |

![sampleの11個のオブジェクトについて、ほどいた大きさとzlibで縮めたファイルの大きさを比べた棒グラフ。小さいオブジェクトは縮めるとかえって大きくなる](img/git-bytes.svg)
<p class="fig-caption">オブジェクトは1つにつき1ファイル。小さいものは、縮めてもほとんど変わらない。</p>

!!! question "考えてみよう　`A01-GIT-001-Q2`"

    - 10日分のコミットは、gc の前は 4,840KiB、gc のあとは 426KiB でした。gc の前、1日分のコミットで増えたのはどんなオブジェクトで、なぜ1日あたり約480KiBも増えたのでしょうか。gc のあと小さくなったのはなぜでしょうか。
    - ブランチを消してもコミットが残ったのは、何がそのコミットを指していたからでしょうか。`git gc` の決まり（何日たつと消すか）と合わせて説明してください。

!!! info "現場では"

    Git は中身から ID を作るので、ID が同じなら中身も同じ、と信じて使えます。CI がコミットの ID でキャッシュを使い回す・リリースのタグにコミットの ID を書くのは、このためです。
    リポジトリが大きく重くなったときは、`git count-objects -v` で大きさを測り、大きなファイルが履歴に入っていないかを調べます。一度コミットした大きなファイルは、消すコミットをしても、過去のコミットのツリーから指されているので残ります。

## AIの仕事を確かめよう

```text
git commit は何を保存しますか。git branch -D でブランチを消すと、コミットはどうなりますか。
```

| 確かめること | どう確かめるか |
|---|---|
| 「差分を保存する」と言っていないか | `git cat-file -p HEAD` → ツリー → ブロブとたどり、その時点の全体を指していることを見る |
| 消したコミットが「すぐ消える」と言っていないか | `git reflog` と `git cat-file -t <ID>` で、まだあるかを確かめる |
| 期限の数字 | `git help gc` の `gc.reflogExpire`・`gc.reflogExpireUnreachable`・`gc.pruneExpire` を読む（設定で変えられる） |

## レビューしよう　`A01-GIT-001-R1`

山田さんのメモ：`05-git/01-internals/review/yamada_note.md`

- 3つの理由を、それぞれこのレッスンの実験の結果で確かめてください。どこが合っていて、どこが違いますか。
- 売上のデータ（会員番号が入る）を毎晩 Git にコミットする、というやり方そのものについて、北村CTOとしてどう返事をしますか。

## Claudeと答え合わせしよう

```text
A01-GIT-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - コミットは、その時点の全体（ツリー）と親を指すオブジェクト。ID は中身のハッシュで、時刻や親も中身に入る
    - 同じ中身は1回だけ保存する。変えたところから上へ ID が変わる
    - ばらばらのオブジェクトは全体をそのまま縮めたもの。パックにすると似たもの同士が差分になり小さくなる
    - ブランチは名札。外しても、reflog と gc の期限のあいだは中身が残る。push したものはほかの場所にも残る

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ブロブの ID が本物と違う | 見出しの大きさを、文字数ではなくバイト数で数えているか。`\0` を入れているか |
| ツリーの ID が違う | ID を16進の文字列ではなく20バイトで入れているか。フォルダの mode は `040000` ではなく `40000` か |
| ファイルが多いときだけツリーの ID が違う | 並べ方：フォルダは名前の後ろに `/` があるものとして比べる（`src` と `src-x` の順） |
| コミットの ID が違う | 最後の改行・空の行・`author` と `committer` の両方・時刻とタイムゾーンの形（`1798178400 +0900`） |
| 実行ファイルだけ違う | `stat` の実行できるかのビットを見て、`100755` にしているか |

!!! next "次のレベル"

    次の `A01-GIT-002` では、秘密の鍵を push してしまった場面を扱います。このレッスンで見た「消しても残る」しくみをもとに、履歴の書きかえ・鍵の無効化・報告の順番を考えます。
