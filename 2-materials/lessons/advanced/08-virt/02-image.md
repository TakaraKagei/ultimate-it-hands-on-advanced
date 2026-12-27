---
id: A01-VIRT-002
title: イメージを守る（消したはずの秘密と、脆弱性の件数）
level: 上級
area: コンテナ
required: true
time_min: 180
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  docker: "29（従来のビルダー）・buildx 0.39"
  debian: "13（python:3.14-slim の土台）"
  python: "3.14"
sources:
  - title: "Docker 文書：Build secrets"
    url: "https://docs.docker.com/build/building/secrets/"
  - title: "Docker 文書：Multi-stage builds"
    url: "https://docs.docker.com/build/building/multi-stage/"
  - title: "Docker 文書：Dockerfile reference（RUN --mount=type=secret・USER）"
    url: "https://docs.docker.com/reference/dockerfile/"
  - title: "OCI Image Format Specification：Image Layer Filesystem Changeset"
    url: "https://github.com/opencontainers/image-spec/blob/main/layer.md"
  - title: "Debian：deb-version(7)"
    url: "https://manpages.debian.org/testing/dpkg-dev/deb-version.7.en.html"
  - title: "Package URL：deb の型の定義"
    url: "https://github.com/package-url/purl-spec/blob/main/types/deb-definition.json"
  - title: "GoogleContainerTools：distroless"
    url: "https://github.com/GoogleContainerTools/distroless"
---

# イメージを守る（消したはずの秘密と、脆弱性の件数）

## このページでできるようになること

- イメージの層を自分で開き、`rm` で消したはずの秘密や、ビルドの引数に残った秘密を見つけられる
- パッケージの一覧と脆弱性の情報から、本当に直すべきものを選べる（Debian のバージョンの比べ方まで含めて）
- 小さな土台・root でない利用者・マルチステージ・署名で、イメージを守る方針を、測った結果で説明できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/02-image/app/app.py` | 最初からある。小さな予約API（標準ライブラリだけ） |
| `08-virt/02-image/builds/` | 最初からある。5つの Dockerfile（fat・slim・leak-copy・leak-arg・multistage） |
| `08-virt/02-image/tools/image_lab.py` | 最初からある。6つを作って、大きさ・道具・秘密・署名を測る |
| `08-virt/02-image/fixtures/` | 最初からある。slim の中のパッケージの一覧・dpkg で比べた結果・練習用の脆弱性情報 |
| `08-virt/02-image/review/yamada_image.md` | 最初からある（`A01-VIRT-002-R1`で調べる） |
| `08-virt/02-image/layers.py` | 自分で作る（`A01-VIRT-002-H1`） |
| `08-virt/02-image/scan.py` | 自分で作る（`A01-VIRT-002-H2`） |

## 案件の場面

!!! case "相談　「重い脆弱性が 37 件」と言われた"

    **本部のセキュリティの担当より：**
    予約APIのイメージをスキャンしたら、重い脆弱性が 37 件ありました。今週中に 0 にしてください。それと、イメージの中に API の鍵が入っていないかも確かめてください。

    **山田さんより：**
    鍵は使ったあと `rm` で消しているので大丈夫です。脆弱性は、全部「無視」に設定すれば 0 になります。

    **北村CTOより：**
    層を開いて、自分の目で確かめましょう。件数を減らすことより、何が入っていて、どれが本当に危ないかを知ることが先です。

## まずイメージをつかもう

!!! analogy "例えると"

    イメージは、透明な板を重ねたものです。上から見ると、いちばん上に見えるものだけが見えます。

    - 板に鍵を置き、次の板で鍵の上に色を塗ると、上からは見えなくなる。でも、横から（板を1枚ずつ）見ると、鍵はそのまま残っている
    - 板の山を人に渡すと、全部の板がいっしょに渡る
    - 封をした封筒（署名）は、中身が変わっていないことを、受け取った人が確かめるためのもの

    **例えが合わないところ：** 本物の層は「上の板がいつも勝つ」だけでなく、消した印（`.wh.`）やディレクトリを隠す印で、下の中身を見えなくします。見えなくするだけで、下の層のデータは消えません。

![透明な板を重ねた山を、虫めがねを持った人が横から見ている。上から見ると色の板で隠れている金色の鍵が、横からははっきり見える。隣には封をした封筒が天秤にのっている](img/image.webp)
<p class="fig-caption">上からは見えない鍵も、板を1枚ずつ見れば見つかる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| イメージ | コンテナの元になるファイルのまとまり。層を重ねてできている |
| Dockerfile | イメージを作る手順。RUN や COPY の行ごとに層が増える |
| 脆弱性 | 攻撃に使われる弱いところ。番号（CVE）で呼ぶ |
| 秘密 | API キー・パスワード・秘密の鍵。イメージに入れると、取り出せる人が増える |
| root で動かす | コンテナの中の root は、破られたときの被害が大きい |

### 層は、足すことしかできない

`docker save` で書き出した tar には、`manifest.json`（設定のファイルと層の tar の並び）・設定・層の tar が入っています。設定の `history` には、各層を作った命令が残ります。Dockerfile の `COPY` や `RUN` は、1つずつ層を足します。

![秘密のファイルを入れた層の上へ、消した印の層が重なる。秘密は前の層で残ったままになる図。右に、前の段で秘密を使い、できたものだけを写すマルチステージを並べた](img/image-leak.svg)
<p class="fig-caption">`rm` は「消した印」の層を足すだけ。前の層の秘密は、イメージを渡すといっしょに渡る。</p>

- **`rm` で消す**：前のレッスンの overlayfs と同じで、上の層に消した印（OCI では `.wh.名前`）ができるだけです
- **ビルドの引数**（`ARG`）：Docker の文書は、ビルドの引数と環境変数は秘密を渡すのに向かない、最終的なイメージに残るから、と書いています。このレッスンの実験では、設定の `history` に値がそのまま出ました
- **マルチステージ**：Docker の文書のとおり、前の段から必要なものだけを次の段へ写せます。ほかのものは、最終的なイメージへ入りません
- **ビルドの秘密**（`RUN --mount=type=secret`）：Dockerfile の文書では、イメージにもビルドのキャッシュにも焼きこまずに秘密を使える、と書かれています。BuildKit（buildx）が要ります

### 脆弱性のスキャンは、一覧と一覧の突き合わせ

スキャナーの多くは、イメージの中のパッケージの一覧（Debian なら `/var/lib/dpkg/status`）を読みます。それを、脆弱性の情報（どのソースパッケージの、どの版で直ったか）と突き合わせます。だから、次の3つで結果が変わります。

- **バージョンの比べ方**：Debian のバージョンは `[epoch:]upstream[-revision]`。数字の部分は数として、ほかは文字として比べ、`~` は何よりも前（空よりも前）に並びます（deb-version(7)）。`1.0~rc1` は `1.0` より古く、`1:0.9` は `2.0` より新しい
- **ソースとバイナリ**：脆弱性の情報は、ふつうソースパッケージ（`openssl`）の単位です。1つのソースから、複数のバイナリパッケージ（`libssl3t64`・`openssl`…）ができます。`bash 5.2.37-2+b10` のように、バイナリだけ作り直したもの（`+bN`）もあります
- **入っているもの**：入っていないパッケージの脆弱性は当てはまりません。入っている道具が多いほど、当てはまる数も、攻撃に使える道具も増えます

!!! question "考えてみよう　`A01-VIRT-002-Q1`"

    - 山田さんは「鍵は使ったあと `rm` で消している」と言いました。`docker run` で中を見ても、鍵は見つかりません。それでも、このイメージを外のレジストリに push してはいけないのはなぜですか。実験の結果で説明してください。
    - 鍵を `ARG` で渡すように直すと、層からは消えました。それでもまだ問題があるのはなぜですか。では、どう渡しますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>層（レイヤー） | イメージを作る、ファイルの変更のまとまり。足すことしかできない |
| <span class="term-star">★</span>マルチステージビルド | 複数の段（FROM）で作り、最後の段に必要なものだけを写すビルド |
| <span class="term-star">★</span>SBOM | ソフトウェアの部品表。イメージに入っているパッケージと、そのバージョンの一覧 |
| ☆digest | イメージの中身から計算した値（sha256）。中身が1バイト変われば変わる。タグと違い、付けかえられない |
| ☆ソースパッケージ | 1つのソースから作るパッケージのまとまり。脆弱性の情報は、ふつうこの単位 |
| ☆distroless | アプリと、それが動くのに要るものだけを入れたイメージ。パッケージの管理の道具やシェルを入れない |

## 自分で作ろう　`A01-VIRT-002-H1`

**作るファイル：** `08-virt/02-image/layers.py`（作業フォルダ`1-workspace`の中）

`docker save` の tar を読み、層を重ね、秘密を探します。チェックでは、実験の leak-copy と同じ並びの tar を、その場で作って確かめます。

<!-- design:08-virt/02-image/layers.py -->
| 作るもの | すること |
|---|---|
| `read_image(path)` | `{"config": 設定の辞書, "layers": [{パス: 中身のバイト列}, …]}`。layers は下から順。ディレクトリの中身は None。パスの先頭の `./` と `/` は取る |
| `merged(image)` | 下から重ねた結果 `{パス: 中身}`（パスの順）。各層で、まず `.wh.名前`（そのパスと下を消す）と `.wh..wh..opq`（そのディレクトリの下を消す）を当て、そのあと層の中身を足す。印のファイルは結果に入れない |
| `find_secrets(image, patterns=None)` | すべての層の全部のファイルを、正規表現で探す。`{"layer", "path", "pattern", "visible"}` のリスト。visible は、重ねた結果に同じ中身で残っているか |
| `DEFAULT_PATTERNS` | AWS のアクセスキー（`AKIA` + 16文字）・秘密鍵の始まり（`-----BEGIN … PRIVATE KEY-----`）・`api_token=値` や `password: 値`（値が空のものは当てはまらない） |
| `history_secrets(image, patterns=None)` | 設定の `history` の `created_by` に当てはまるもの。`{"step", "created_by"}` のリスト |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-VIRT-002-H1
```

## 自分で作ろう　`A01-VIRT-002-H2`

**作るファイル：** `08-virt/02-image/scan.py`

`fixtures/dpkg_compare.json` は、30組のバージョンを本物の `dpkg --compare-versions` で比べた結果です。自分の `compare` が全部同じ答えを出すまで直します。

<!-- design:08-virt/02-image/scan.py -->
| 作るもの | すること |
|---|---|
| `split(v)` | `(epoch, upstream, revision)`。epoch がなければ 0、revision（最後の `-` の後ろ）がなければ `"0"` |
| `compare(a, b)` | a が古ければ -1、同じなら 0、新しければ 1。epoch は数で、upstream と revision は deb-version(7) の決まりで比べる（文字の部分と数字の部分を交互に。`~` は何よりも前、英字はほかの記号より前） |
| `parse_status(text)` | dpkg の status から、Status が `install ok installed` のものだけを `{"name", "version", "arch", "source", "source_version"}` に。Source がなければ名前と同じ。`Source: bash (5.2.37-2)` の形なら、かっこの中が source_version、なければ Version。名前の順 |
| `scan(packages, advisories)` | source が同じで、source_version が fixed より古いもの（fixed が null なら、まだ直っていないので当てはまる）。`{"id", "source", "packages", "installed", "fixed", "severity"}`。packages はその source のパッケージの名前（順に並べる）。並べ方は重さ（critical → low）、そのあと id |
| `sbom(packages, image_name)` | CycloneDX の形の、いちばん小さい部品表。各部品に purl `pkg:deb/debian/名前@バージョン?arch=…`（バージョンの `+` などは `%2B` に。`:` はそのまま） |
<!-- /design -->

```bash
python check.py A01-VIRT-002-H2
```

## 測ってみよう

```bash
python 08-virt/02-image/tools/image_lab.py
```

手元にある `python:3.14` と `python:3.14-slim` だけを使います（新しくダウンロードはしません）。作るイメージの名前は `uitho-img-` で始まり、最後に消します。秘密は練習用のにせもの（`uitho-dummy-token-…`）です。

| 試したこと | 結果 |
|---|---|
| fat（`python:3.14`・root・shell の形の CMD） | 405.7 MB・パッケージ 469 個。gcc・make・curl・wget・git・ssh まで入っている。uid 0 |
| slim（`python:3.14-slim`・uid 10001・exec の形） | 44.1 MB・パッケージ 87 個。道具は sh・bash・apt-get・perl。uid 10001 |
| leak-copy（`COPY secret.env` → `RUN … rm`） | 層 4 の `app/secret.env` に秘密がそのまま。層 5 には `app/.wh.secret.env` だけ。`docker run` の中には見えない |
| leak-arg（`ARG API_TOKEN`） | 層のファイルには残らない。設定の `history` に <code>&#124;1 API_TOKEN=uitho-dummy-token-7f3a9c /bin/sh -c …</code> |
| multistage（前の段で秘密を使い、できたものだけ写す） | 層にも history にも秘密はない。uid 10001 |
| secret-mount（`RUN --mount=type=secret`・buildx 0.39） | ビルドの中では読めた（長さ 24 と表示）。層にも history にも秘密はない |
| slim の digest に ssh-keygen で署名し、確かめる | `Good "uitho-image" signature` |
| app.py の1文字を変えて作り直し、同じ署名で確かめる | digest が変わり、`incorrect signature` |
| 自分の compare と dpkg を30組で比べる | 30組すべて同じ答え（模範解答） |
| slim の 87 個のパッケージと、練習用の脆弱性情報 9 件を突き合わせる | 当てはまるのは 4 件（下の表） |

![イメージの大きさとパッケージの数の棒グラフ。python:3.14は405.7MBで469個、python:3.14-slimは44.1MBで87個](img/image-base.svg)
<p class="fig-caption">土台を変えるだけで、大きさも、入っている道具も、ひと桁減る。</p>

| 練習用の情報 | 入っている版 → 直った版 | 判定 | 理由 |
|---|---|---|---|
| zlib（critical） | `1:1.3.dfsg+really1.3.1-1+deb13u1` → `…+deb13u2` | 当てはまる | u1 は u2 より古い |
| openssl（high） | `3.5.10-1~deb13u1` → `3.5.10-1~deb13u2` | 当てはまる | 3つのパッケージ（libssl3t64・openssl・openssl-provider-legacy）に出る |
| perl（medium） | `5.40.1-6+deb13u1` → なし | 当てはまる | まだ直っていない。土台を新しくしても消えない |
| bash（low） | `5.2.37-2`（バイナリは `+b10`）→ `5.2.37-2+deb13u1` | 当てはまる | ソースのバージョンで比べる |
| glibc | `2.41-12+deb13u6` → `…+deb13u5` | 当てはまらない | もう新しい |
| sqlite3 | `3.46.1-7+deb13u2` → 同じ | 当てはまらない | 直った版そのもの |
| tzdata | `2026f-0+deb13u1` → `2026a-1` | 当てはまらない | f は a より後 |
| ncurses | `6.5+20250216-2` → `6.5+20250216-2~deb13u1` | 当てはまらない | `~` の付いた版は、付かない版より古い |
| curl | 入っていない | 当てはまらない | slim には curl が入っていない |

![イメージのdigestに秘密の鍵で署名し、公開鍵で確かめると合う。中身を1文字変えたイメージでは、同じ署名が合わない](img/image-sign.svg)
<p class="fig-caption">署名するのはタグではなく digest。タグ（`latest`）は、あとから別のイメージに付けかえられる。</p>

!!! question "考えてみよう　`A01-VIRT-002-Q2`"

    - 本部から「重い脆弱性 37 件」と言われました。全部を「無視」にすると何が困りますか。このレッスンの表のように、件数を本当に減らすには、どの順で何をしますか。
    - 「まだ直っていない」（perl）ものは、土台を新しくしても消えません。どう扱いますか。判断に使う情報を2つ以上あげてください。

!!! info "現場では"

    スキャンには Trivy・Grype、SBOM の作成には Syft、署名には Sigstore の cosign などの道具を使います。どれも、このレッスンで作った「パッケージの一覧を読む・版を比べる・digest に署名する」を、本物の脆弱性データベースと鍵の管理つきで行います。
    スキャンは一度きりではなく、毎日のように走らせます。昨日 0 件だったイメージにも、今日見つかった脆弱性が当てはまるからです。

## AIの仕事を確かめよう

```text
Python の Web API 用の Dockerfile を書いてください。外部 API の鍵を使います。本番向けにしてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 鍵を `ARG`・`ENV`・`COPY` で入れていないか | 自分の `layers.py` で、作ったイメージの層と history を探す |
| 土台が大きすぎないか、root で動いていないか | `docker image inspect` の Size と Config.User |
| `apt-get upgrade` や `latest` を使っていないか | 同じ Dockerfile で、日によって中身が変わらないか（版や digest を固定しているか） |

## レビューしよう　`A01-VIRT-002-R1`

山田さんの対応：`08-virt/02-image/review/yamada_image.md`

- 6つの項目のそれぞれで、何が起きるかを、このレッスンで測ったことを使って説明してください。
- 直した対応（土台・秘密の渡し方・タグと digest・スキャンの回数・直せないものの扱い）を書いてください。

## Claudeと答え合わせしよう

```text
A01-VIRT-002-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 層は足すことしかできない。`rm` で消しても、秘密は前の層に残り、イメージといっしょに渡る
    - 秘密は `ARG`・`ENV`・`COPY` で入れない。ビルドの秘密のマウントか、マルチステージの前の段で使う。入れてしまった鍵は、作り直すだけでなく、鍵そのものを取りかえる
    - スキャンの件数は、入っているパッケージの数と、版の比べ方で決まる。小さな土台にすると、件数も攻撃に使える道具も減る
    - 脆弱性の情報はソースパッケージの単位。`~` や `+bN` を含む Debian の版は、文字列としては比べられない
    - 署名と確かめは digest に対して行う。タグは付けかえられる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| merged で、消したはずのファイルが残る | 各層で、印を当ててから中身を足しているか。`.wh.` の後ろの名前と、ディレクトリをつないでいるか |
| `.wh..wh..opq` で、ディレクトリそのものまで消える | 消すのは「そのディレクトリの下」だけ。ディレクトリは残る |
| `1.0~rc1` と `1.0` の比べ方が dpkg と違う | `~` を、空（文字列の終わり）よりも前に並べているか |
| `1.a` と `1.+` の比べ方が dpkg と違う | 文字の部分では、英字を記号（`+` など）より前に並べているか |
| `2.0` と `10.0` の比べ方が違う | 数字の部分を、文字ではなく数として比べているか |
| `bash` が当てはまらない | バイナリの Version ではなく、Source のかっこの中の版で比べているか |
| `uitho-img-` のイメージが残っている | `docker images` で探し、`docker image rm` で消す |

!!! next "次のレベル"

    次の `A01-VIRT-003` では、Compose で複数のコンテナをつなぎ、起動の順番・健康チェック・環境ごとの設定の分け方を測りながら学びます。
