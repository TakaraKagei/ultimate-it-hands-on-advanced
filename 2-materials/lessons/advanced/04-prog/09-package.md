---
id: A01-PROG-009
title: 配布できるパッケージ（社内で共通の部品を配る）
level: 上級
area: プログラミング
required: false
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  python: "3.14"
  pip: "26.1"
sources:
  - title: "Python Packaging User Guide：Binary distribution format（wheel）"
    url: "https://packaging.python.org/en/latest/specifications/binary-distribution-format/"
  - title: "Python Packaging User Guide：Core metadata specifications"
    url: "https://packaging.python.org/en/latest/specifications/core-metadata/"
  - title: "Python Packaging User Guide：Version specifiers"
    url: "https://packaging.python.org/en/latest/specifications/version-specifiers/"
  - title: "Python Packaging User Guide：Entry points specification"
    url: "https://packaging.python.org/en/latest/specifications/entry-points/"
  - title: "PEP 517：A build-system independent format for source trees"
    url: "https://peps.python.org/pep-0517/"
  - title: "pip ドキュメント：Secure installs"
    url: "https://pip.pypa.io/en/stable/topics/secure-installs/"
  - title: "Semantic Versioning 2.0.0"
    url: "https://semver.org/"
---

# 配布できるパッケージ（社内で共通の部品を配る）

## このページでできるようになること

- `pip install .` のあいだに何が起きているか（組み立て係・wheel・メタデータ）を説明できる
- 小さな組み立て係（ビルドバックエンド）を自分で作り、本物の pip で入れられる wheel を作れる
- バージョンの並び方と条件（`>=`・`~=`・`==2.*`）を実装し、依存のぶつかりを解いて説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `04-prog/09-package/uitho-points/` | 最初からある。配りたい部品（`pyproject.toml` とパッケージ） |
| `04-prog/09-package/review/yamada-points/` | 最初からある（`A01-PROG-009-R1`で調べる） |
| `04-prog/09-package/tools/build.py`・`try_install.py` | 最初からある。wheel を作って中身を見る・新しい仮想環境に pip で入れる |
| `04-prog/09-package/tools/check_python.py`・`resolve_demo.py` | 最初からある。古い Python の文法で読めるか・依存の解決を試す |
| `04-prog/09-package/uitho-points/minibuild.py` | 自分で作る（`A01-PROG-009-H1`） |
| `04-prog/09-package/verspec.py` | 自分で作る（`A01-PROG-009-H2`） |

ここで使う道具はすべて Python の標準ライブラリと pip だけです。インターネットからは何もダウンロードしません（pip は `--no-index` で動かします）。

## 案件の場面

!!! case "相談　ポイントの計算が3か所でずれている"

    **北村CTOより：**
    ポイントの計算のファイルを、注文サービス・レジ・会員サイトにコピーして使っています。1か所を直しても、ほかは古いままです。社内で配れる部品にして、バージョンで管理したいです。

    **山田さんより：**
    パッケージにして、2.1.1 を出しました。小さな修正なので、みなさんそのまま上げてください。

## まずイメージをつかもう

!!! analogy "例えると"

    各店でソースの作り方を写すのをやめ、中央の厨房で同じびんに詰めて配ります。

    - びん（wheel）には、中身と一緒に、ラベル（名前・版・要る道具）と中身の一覧（RECORD）が付く
    - 版の番号は約束。「いちばん上の数が変わったら、使い方が変わった」と分かる
    - 店は「2.x のソースならどれでもよい」と条件で頼める（`>=2.0,<3`）

    **例えが合わないところ：** ソフトでは、部品が別の部品に頼っています。頼まれた条件がぶつかると、どの組み合わせを選ぶかを機械が探します（依存の解決）。

![左の3つの店は、ソースの作り方を手で写し、ソースの色がそれぞれ違う。右の中央の厨房は、同じソースを同じびんに詰める。配達の人がそれをまとめて運ぶ](img/package.webp)
<p class="fig-caption">写して配ると、少しずつずれる。詰めて配れば、どこでも同じものが届く。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| import の探し方 | Python は、sys.path のフォルダを順に探す |
| 仮想環境 | プロジェクトごとに、入れる部品を分ける箱（venv） |
| pip | PyPI などから部品を取ってきて、仮想環境に入れる |
| zip | 複数のファイルを 1 つにまとめる形。wheel の中身も zip |
| バージョンの番号 | 1.4.2 なら、左から大きい変更・機能の追加・直しの順 |

### pip install . のあいだに起きていること

![組み立て係がpyproject.tomlからwheelを作り、pipがwheelの中身からimportできる場所・コマンド・版の情報を作る流れを表した図](img/pkg-wheel.svg)
<p class="fig-caption">pip は自分で組み立てない。pyproject.toml に書かれた「組み立て係」を呼ぶ。</p>

| 決まり（説明の文書） | 中身 |
|---|---|
| 組み立て係の口（PEP 517） | `build_wheel` と `build_sdist` が必ず要る口。`backend-path` を書くと、組み立て係のコードをプロジェクトの中に置ける |
| wheel のファイル名 | `{名前}-{版}-{Python のタグ}-{ABI のタグ}-{OS のタグ}.whl`。名前は `-_.` の連続を `_` にし、小文字にする |
| メタデータ | 必ず要るのは `Metadata-Version`・`Name`・`Version`。ほかは任意 |
| RECORD | RECORD 自身以外のすべてのファイルに、sha256 以上のハッシュを書く |
| コマンド（entry points） | `console_scripts` に書いた名前ごとに、入れるときにコマンドが作られる |

このレッスンの組み立て係は `build_wheel` だけを作ります（`pip install .` はこれだけで動くことを確かめました）。本物の組み立て係は、ソースを配る `build_sdist` も持ちます。

### バージョンと条件

- 並び方：`1.0a1 < 1.0b1 < 1.0rc1 < 1.0 < 1.0.post1 < 1.0.1`。`1.0` と `1.0.0` は同じ
- `~=2.2` は「`>=2.2` かつ `==2.*`」。`==1.4.*` は前の部分が一致するもの
- pre-release（a・b・rc）は、求めないかぎり条件に含めない（条件に pre-release を書いたときは含める）
- 版の約束（Semantic Versioning）：使い方が変わる（互換がない）ならいちばん上（MAJOR）、互換のある機能を足すなら真ん中（MINOR）、互換のある修正なら最後（PATCH）を上げる

![条件ごとに、どのバージョンを含むかを丸で表した図。2.0rc1と3.0rc1はどの条件にも含まれない](img/pkg-spec.svg)
<p class="fig-caption">`~=2.2` は 2.2 以上で 3 より前。`<2.0` は 2.0rc1 を含まない。</p>

!!! question "考えてみよう　`A01-PROG-009-Q1`"

    - wheel の METADATA に `Requires-Python` を正しく書くと、使う人にとって何がよいでしょうか。書かなかったら、何が起きますか。
    - 社内の部品（ライブラリ）の依存を `packaging==24.0` のように1つの版に固定すると、使う側で何が起きやすいでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>wheel | 入れるだけで使える形に組み立てたパッケージ（中身は zip） |
| <span class="term-star">★</span>pyproject.toml | 名前・版・依存・組み立て係などを書く、プロジェクトの設定ファイル |
| <span class="term-star">★</span>依存の解決 | 頼まれた条件をすべて満たす、パッケージの版の組み合わせを探すこと |
| ☆ビルドバックエンド | pyproject.toml の指定で pip が呼ぶ、wheel を組み立てる係 |
| ☆メタデータ | パッケージの名前・版・要る Python・依存などの情報 |
| ☆Semantic Versioning | 版の番号の変え方で、互換があるかを伝える約束 |

## 自分で作ろう　`A01-PROG-009-H1`

**作るファイル：** `04-prog/09-package/uitho-points/minibuild.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 04-prog/09-package/uitho-points/minibuild.py
```

<!-- design:04-prog/09-package/uitho-points/minibuild.py -->
| 作るもの | すること |
|---|---|
| `read_project(root)` | `tomllib` で pyproject.toml を読み、name・version・summary・requires_python・dependencies・scripts・packages（`[tool.minibuild]`）の dict。name か version がなければ `ValueError` |
| `dist_name(name)`・`wheel_name(project)` | `-_.` の連続を `_` にして小文字。`{dist_name}-{version}-py3-none-any.whl` |
| `metadata_text(project)` | `Metadata-Version: 2.1`・`Name`・`Version` の順に始め、`Summary`・`Requires-Python`・依存ごとの `Requires-Dist` を続ける |
| `record_line(path, data)` | `パス,sha256=<ハッシュ>,<バイト数>`。ハッシュは sha256 を URL で使える base64 にし、末尾の `=` を取る |
| `build(root, out_dir)` | packages の .py（`__pycache__` は入れない。`__init__.py` がなければ `ValueError`）と、`{dist_name}-{version}.dist-info/` の METADATA・WHEEL（`Wheel-Version: 1.0`・`Root-Is-Purelib: true`・`Tag: py3-none-any`）・entry_points.txt（scripts があるとき）・RECORD（最後に `…/RECORD,,`）を zip にし、ファイル名を返す。同じ中身なら同じ wheel になるよう、zip の時刻をそろえる |
| `build_wheel(wheel_directory, config_settings=None, metadata_directory=None)` | このファイルのあるフォルダを build する（pip が呼ぶ口） |
<!-- /design -->

```bash
python check.py A01-PROG-009-H1
```

## 自分で作ろう　`A01-PROG-009-H2`

**作るファイル：** `04-prog/09-package/verspec.py`

<!-- design:04-prog/09-package/verspec.py -->
| 作るもの | すること |
|---|---|
| `Version.parse(s)` | `数(.数)*`、続けて任意で `a`・`b`・`rc` と数、任意で `.post数`。読めなければ `ValueError`。比べられ、`hash` でき、`str` で元の形に戻る。末尾の0は同じと見なす。`is_pre` |
| `Spec(text)` | `~=`・`==`・`!=`・`<=`・`>=`・`<`・`>` をカンマでつないだ条件（すべて満たす）。`==X.*`・`!=X.*` は前の部分の一致。`~=` は数が1つなら `ValueError` |
| `Spec.contains(v, pre=False)` | pre-release は、`pre=True` か、`!=` 以外の条件に pre-release が書かれているときだけ含める。`<V` は V の pre-release を含まず、`>V` は V の post-release を含まない |
| `resolve(index, requirements, pre=False)` | index は `{名前: {版: [依存, ...]}}`。名前は `-_.` を `-` にして小文字で比べる。出てきた順に、条件に合う新しい版から試し、ぶつかったら戻って次を試す。`{名前: 版}` を返す |
| `ResolutionError` | 解けないときに出す。説明に、合う版がないパッケージの名前と、だれが何を求めたか（`uitho-receipt 1.0.0 が >=2.0` など）を入れる |
<!-- /design -->

```bash
python check.py A01-PROG-009-H2
```

![レジの依存を解くとき、新しいuitho-receipt 1.0.0はuitho-pointsの条件とぶつかって失敗し、戻って0.9.0を試すと全部の条件に合う組み合わせが決まる様子を表した図](img/pkg-resolve.svg)
<p class="fig-caption">解けても、黙って古い版が選ばれることがある。結果の一覧を見る習慣をつける。</p>

## 測ってみよう

```bash
cd 04-prog/09-package     # 1-workspace で、作業フォルダの .venv を使う
python tools/build.py uitho-points
python tools/try_install.py
python tools/resolve_demo.py
```

| 試したこと | 結果（この教室のパソコン） |
|---|---|
| 自作の組み立て係で wheel を2回作る | ファイル7つ。2回の sha256 が一致 |
| 新しい仮想環境に `pip install --no-index` | 入った。`uitho-points 4000 gold --campaign` は 400、`--version` は 2.1.0 |
| requires-python を `>=3.15` にして入れる | pip が止める：`requires a different Python: 3.14.6 not in '>=3.15'` |
| wheel の中の core.py だけ書きかえ、RECORD は古いまま入れる | **pip は入れてしまった**（上限が900になった）。RECORD のハッシュは、入れるときの改ざんの確かめにはならない |
| 自作の verspec を packaging（pip が使う部品）と比べる | 並び方5,000組、条件の判定1万回で、すべて一致（このレッスンで扱う形の範囲） |
| `resolve_demo.py` | 注文サービスは解ける。レジは解けるが uitho-receipt が 0.9.0 に戻る。古い会員サイトは解けない |

!!! question "考えてみよう　`A01-PROG-009-Q2`"

    - RECORD のハッシュが改ざんを防がないなら、社内の部品が途中で書きかえられていないことは、どう確かめますか。
    - レジの依存が「解けたけれど古い版になった」ことに、どうすれば気づけますか。

!!! info "現場では"

    組み立て係は、広く使われているもの（pyproject.toml の `build-backend` に書く）を使います。自分で作るのは、しくみを知るためです。
    サービス（アプリ）は、解いた結果をすべて固定したファイル（ロックファイル）で入れ、同じ組み合わせを再現します。pip には、入れるファイルのハッシュを書いておき、合わないものを入れない hash-checking モード（`--require-hashes`）があります。部品（ライブラリ）の依存は、範囲（`>=24`）で書きます。

## AIの仕事を確かめよう

```text
uitho-points を社内に配れるように、pyproject.toml を書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| requires-python | コードが使う文法と合っているか（`tools/check_python.py`） |
| 依存の書き方 | 部品なのに `==` で固定していないか |
| 入れるものの範囲 | テストやメモまで wheel に入っていないか（`tools/build.py` で中身を見る） |

## レビューしよう　`A01-PROG-009-R1`

山田さんの 2.1.1：`04-prog/09-package/review/yamada-points/`（`pyproject.toml`・`CHANGELOG.md`・コード）

- 「小さな修正なので、そのまま上げてください」は正しいでしょうか。版の番号、Python の版、依存、wheel の中身の4つの観点で調べ、問題を挙げてください（`tools/build.py` と `tools/check_python.py` を使ってよい）。
- それぞれをどう直すかを書いてください。

## Claudeと答え合わせしよう

```text
A01-PROG-009-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - `pip install .` は、pyproject.toml に書かれた組み立て係が作った wheel を入れている
    - wheel のメタデータ（版・要る Python・依存）は、使う人の環境を守る約束になる
    - 版の番号は互換の約束。使い方が変わるなら、いちばん上を上げる
    - 依存の解決は、黙って古い版を選ぶことがある。結果を固定し、見て確かめる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| pip が組み立て係を見つけられない | `backend-path = ["."]` と、`build-backend` の名前がファイル名と同じか |
| pip が「RECORD」について文句を言う | RECORD の最後の行が `…/RECORD,,` か。パスの区切りが `/` か |
| コマンドが作られない | entry_points.txt の1行目が `[console_scripts]` か |
| 2回作ると wheel が変わる | `ZipInfo` に決まった時刻を入れているか |
| `1.0` と `1.0.0` が別の版になる | 比べる前に、末尾の0を取りのぞいているか |
| 解決が終わらない・同じ失敗を繰り返す | 戻るときに、試した版の条件を取り消しているか |

!!! next "次のレベル"

    次のレッスンでは、誰も触れない古いコードを、今の動きを固定するテストで守りながら、少しずつ安全に書きかえます。
