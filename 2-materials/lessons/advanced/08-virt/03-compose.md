---
id: A01-VIRT-003
title: Composeの環境分けと台数（本番と開発で設定が違う）
level: 上級
area: コンテナ
required: true
time_min: 150
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  docker: "29"
  python: "3.14"
  postgres: "18"
sources:
  - title: "Docker 文書：Compose file reference：Merge"
    url: "https://docs.docker.com/reference/compose-file/merge/"
  - title: "Docker 文書：Compose file reference：Interpolation"
    url: "https://docs.docker.com/reference/compose-file/interpolation/"
  - title: "Docker 文書：Using profiles with Compose"
    url: "https://docs.docker.com/compose/how-tos/profiles/"
  - title: "Docker 文書：Compose file reference：depends_on・profiles（Workload specification）"
    url: "https://docs.docker.com/reference/compose-file/workload-spec/"
  - title: "Docker 文書：Networking in Compose"
    url: "https://docs.docker.com/compose/how-tos/networking/"
  - title: "Docker 文書：Environment variables precedence"
    url: "https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/"
---

# Composeの環境分けと台数（本番と開発で設定が違う）

## このページでできるようになること

- 土台のファイルに、開発用・本番用のファイルを重ねる決まり（後ろが勝つ・足す・キーで置きかえる）を、自分が書いたコードを使って説明できる
- 変数の埋め方（`${VAR:-既定}`・`${VAR:?}` など）とプロファイルで、環境ごとの違いを安全に分けられる
- 起動の順番・健康チェック・台数・ポートの衝突を、Compose が docker にさせていることとして測り、設計に生かせる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/03-compose/stack/` | 最初からある。`compose.yaml`（土台）・`compose.override.yaml`（開発）・`compose.prod.yaml`（本番）・`env.dev`・`env.prod` |
| `08-virt/03-compose/app/` | 最初からある。ホスト名を返す小さなサーバーと、DB に1回だけつなぐプログラム |
| `08-virt/03-compose/tools/compose_lab.py` | 最初からある。Compose がしていることを、docker のコマンドだけで再現して測る |
| `08-virt/03-compose/review/yamada_compose.md` | 最初からある（`A01-VIRT-003-R1`で調べる） |
| `08-virt/03-compose/compose_merge.py` | 自分で作る（`A01-VIRT-003-H1`） |
| `08-virt/03-compose/compose_plan.py` | 自分で作る（`A01-VIRT-003-H2`） |

## 案件の場面

!!! case "相談　本番と開発で、設定が少しずつ違う"

    **山田さんより：**
    開発の `compose.yaml` をコピーして本番用を作りました。混む日は `--scale api=4` で4台にします。DB は `depends_on` にしてあるので、先に起動します。

    **白石さん（SRE）より：**
    先月、本番だけ LOG_LEVEL が debug のままでした。コピーした2つのファイルの、片方だけ直したのが原因です。

    **北村CTOより：**
    Compose が中で docker に何をさせているかを、作って測ってから決めましょう。重ねる決まりが分かれば、コピーはいりません。

## まずイメージをつかもう

!!! analogy "例えると"

    店の作り方を書いたカードが1枚あります（土台）。平日用・本番用の違いは、透明な色の板に書いて、カードの上に重ねます。

    - 重ねた板に書いたことが勝つ。書いていないところは、下のカードのまま
    - オーブン（DB）が温まる前に生地を入れても焼けない。ランプ（健康チェック）が緑になるまで待つ
    - 同じ店員を3人並べると、お客さんの列は3つに分かれる。ただし、きれいに3等分になるとは限らない

    **例えが合わないところ：** 透明な板は「上が全部勝つ」だけですが、Compose はリストの種類によって、足したり、キーで置きかえたりします。その決まりを知らないと、思った結果になりません。

![壁の額に黄色と青の透明な板が重なっている。中央では料理人が生地をのせた盆を持ってオーブンの前で待ち、右では同じ姿の店員3人が1つのカウンターに並んでお客さんを迎えている](img/compose.webp)
<p class="fig-caption">重ねる・待つ・並べる。Compose の3つの仕事。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| プロジェクト | `name:`（なければフォルダの名前）。ネットワーク・ボリューム・コンテナの名前の頭に付く |
| ネットワーク | プロジェクトごとに `プロジェクト_default` ができ、各サービスは自分の名前で内部の DNS に登録される |
| ボリューム | 名前つきボリューム（`dbdata:/…`）は docker が管理し、`down` しても残る（`down -v` で消える）。パス（`./app:/app`）はホストのフォルダをそのまま見せる |
| 変数の2つの使い道 | `.env`（や `--env-file`）の値は、Compose のファイルの `${…}` を埋めるのに使う。`env_file:` と `environment:` は、コンテナの中の環境変数になる |
| 環境変数の強さ | 強い順に、`docker compose run -e`・シェルや env のファイルから埋めた値・`environment`・`env_file`・イメージの `ENV` |

### 重ねる決まり

`docker compose -f compose.yaml -f compose.prod.yaml` のように複数のファイルを渡すと、前から順に重ねます。`-f` を付けなければ、`compose.yaml` に `compose.override.yaml` が自動で重なります。

![土台と本番用の2つのファイルを重ねた結果。commandは置きかえ、environmentは名前ごとに後ろが勝ち、portsは足し、volumesは中のパスが同じなら置きかえる](img/compose-merge.svg)
<p class="fig-caption">「後ろが勝つ」は値の話。リストは、種類によって足すか、キーで置きかえる。</p>

- **辞書**：足りないキーを足し、同じキーは中身をさらに重ねる。値（文字列・数）は後ろが勝つ
- **リスト**：ふつうは後ろを足す（`dns` など）。`ports` は同じ指定を重ねず、`volumes` はコンテナの中のパスが同じものを置きかえる
- **置きかえ**：`command`・`entrypoint`・`healthcheck.test` は、足さずに後ろで置きかえる
- **消す・まるごと替える**：YAML のタグ `!reset` で前の値を消し、`!override` で決まりを無視してまるごと替える

### 変数とプロファイル

| 書き方 | 意味 |
|---|---|
| `${VAR}`・`$VAR` | VAR の値。決まっていなければ空（警告が出る） |
| `${VAR:-既定}`・`${VAR-既定}` | コロンあり：決まっていないか空なら既定。コロンなし：決まっていないときだけ既定 |
| `${VAR:?メッセージ}`・`${VAR?メッセージ}` | 決まっていない（コロンありなら空も）なら、エラーで止める |
| `${VAR:+替え}`・`${VAR+替え}` | 決まっていれば（コロンありなら空でなければ）替え、そうでなければ空 |
| `$$` | `$` そのもの（コンテナの中のシェルに渡す） |

`profiles` のないサービスはいつも使い、`profiles` のあるサービスは、`--profile` などでそのプロファイルを有効にしたときだけ使います。

!!! question "考えてみよう　`A01-VIRT-003-Q1`"

    - `depends_on: [db]` と書いたのに、API が「Connection refused」で落ちました。なぜですか。実験の3つの書き方（待たない・健康を待つ・やり直す）の結果を使って説明してください。
    - 実験では、DB が TCP でつながるようになったのは 0.62 秒より前なのに、健康になったと分かったのは 1.07 秒でした。この差はどこから来ますか。本番の設定で気をつけることは何ですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>Compose のファイルの重ね合わせ | 複数のファイルを前から順に重ね、1つの設定にすること |
| <span class="term-star">★</span>ヘルスチェック | コンテナが仕事をできる状態かを、決まった間隔で確かめる命令 |
| <span class="term-star">★</span>レプリカ | 同じサービスのコンテナを、何台か並べたもの |
| ☆プロファイル | 指定したときだけ使うサービスの印 |
| ☆変数の展開（interpolation） | Compose のファイルの `${…}` を、値で埋めること |
| ☆ネットワークの別名（alias） | ネットワークの中で、コンテナを呼べる名前。同じ別名を複数のコンテナに付けられる |

## 自分で作ろう　`A01-VIRT-003-H1`

**作るファイル：** `08-virt/03-compose/compose_merge.py`（作業フォルダ`1-workspace`の中）

チェックでは、`stack/` の3つのファイルを `yaml.safe_load` で読んだ辞書を渡します。`!reset`・`!override` は扱いません。

<!-- design:08-virt/03-compose/compose_merge.py -->
| 作るもの | すること |
|---|---|
| `parse_env(text)` | `KEY=VALUE` の行を辞書に。空行と `#` の行は飛ばし、値の両側の `"` か `'` は外す。空の値も残す |
| `InterpolationError`・`interpolate(s, env, warnings=None)` | 上の表の書き方を全部埋める（入れ子の `${A:-${B}}` も）。決まっていない変数は空にし、warnings に名前を足す。`?` の書き方で止めるときは InterpolationError |
| `interpolate_all(obj, env, warnings=None)` | 辞書とリストの中の、文字列の値を全部埋める（キーは埋めない） |
| `merge(base, over)` | 上の「重ねる決まり」のとおり。サービスの `environment`・`labels` は `["K=V"]` の形も辞書にそろえ、名前ごとに後ろが勝つ。元の辞書は変えない |
| `deps(svc)` | `depends_on` を `{名前: {"condition", "required"}}` に（短い書き方は `service_started`・必須） |
| `effective(docs, env, profiles=())` | 重ねて、埋めて、使うサービスを選ぶ。`{"name", "services", "volumes", "warnings", "errors"}`。services は名前の順で、environment・labels は辞書に。使うサービスが、使わないサービスに必須で依存していたら errors に `[サービス, 依存先]`。`required: false` なら warnings に `"worker -> migrate"` |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-VIRT-003-H1
```

## 自分で作ろう　`A01-VIRT-003-H2`

**作るファイル：** `08-virt/03-compose/compose_plan.py`（H1 の `compose_merge.py` を使う）

<!-- design:08-virt/03-compose/compose_plan.py -->
| 作るもの | すること |
|---|---|
| `order(services)` | 起動の段のリスト（各段は名前の順）。services にない依存先は数えない。輪になっていたら ValueError（輪に入っているサービスの名前を入れる） |
| `replicas(svc, scale=None)`・`container_names(project, name, n)` | 台数（scale、なければ `deploy.replicas`、なければ 1）・`["komorebi-api-1", …]` |
| `port_conflicts(services, scale=None)` | 2台以上でホストのポートを決めている（`"api: 3台で 8000 を取り合う"`）・別のサービスが同じ IP とポートを使う（`"api と web: 0.0.0.0:8000/tcp"`）。ホストのポートがないものは衝突しない |
| `start_times(services, ready, finish)` | 各サービスが起動する時刻。`service_started` は依存先の起動の時刻、`service_healthy` はそれに `ready[依存先]`、`service_completed_successfully` は `finish[依存先]` を足す。いちばん遅いものに合わせる |
| `docker_run(project, name, svc, index=1)` | 1台ぶんの `docker run` の引数のリスト。名前・ネットワーク（`プロジェクト_default`）・別名・`-e`（名前の順）・ヘルスチェック・`-p`・`-v`（名前つきボリュームは `プロジェクト_名前`）・イメージ・command の順 |
<!-- /design -->

```bash
python check.py A01-VIRT-003-H2
```

## 測ってみよう

```bash
python 08-virt/03-compose/tools/compose_lab.py
```

この手元の Docker には Compose が入っていません。そこで、Compose がしていること（ネットワークを作る・別名を付ける・健康を待つ・台数を並べる）を、docker のコマンドだけで1つずつ再現します。使うのは手元にある `postgres:18` と `python:3.14-slim` だけで、ポートは開けません。名前は `uitho-cmp-` で始まり、最後に全部消します。

| 試したこと | 結果 |
|---|---|
| DB を起動してすぐ、アプリが db:5432 に1回つなぐ（待たない） | `ConnectionRefusedError`・終了コード 1 |
| `pg_isready` のヘルスチェック（1秒ごと）が healthy になるまで待つ | 1.07 秒で healthy。そのあとアプリは 0.022 秒でつながった |
| 待たずに起動し、`--restart on-failure` でやり直す | 2回やり直して、0.62 秒でつながった |
| 同じ別名 `app` のコンテナを3つ作り、DNS で `app` を引く | 3つの IP が返る。返る順番は毎回変わる |
| `app` に 60 回送る | app-1 に 13 回・app-2 に 20 回・app-3 に 27 回 |
| 0.1 秒ごとに送りながら、app-3 を止める（SIGTERM を処理するサーバー） | 止まるまで 0.14 秒。失敗 0 回。止めたあとは app-1 と app-2 だけに届いた |

![DBの起動から健康になるまで1.07秒。待たずにつなぐと失敗し、健康を待つと成功し、やり直しの設定では2回やり直してつながった](img/compose-startup.svg)
<p class="fig-caption">「起動した」と「仕事ができる」は違う。ヘルスチェックは間隔ごとにしか見ないので、その分だけ遅れて分かる。</p>

![同じ別名の3台に60回送った届き先は13回・20回・27回。途中でapp-3を止めても失敗は0回で、残りの2台に届いた](img/compose-dns.svg)
<p class="fig-caption">DNS が IP を全部返し、呼ぶ側が最初の1つを使う。だから均等にはならない。</p>

!!! question "考えてみよう　`A01-VIRT-003-Q2`"

    - 山田さんは「4台にすれば、Docker が均等に振り分ける」と言いました。実験の結果から、何が起きると予想しますか。均等に振り分けたいとき、何を足しますか。
    - `compose.prod.yaml` の api は `deploy.replicas: 3` で、ports に `"8000:8000"` が残っています。この設定で起動すると、何が起きますか。どう直しますか。

!!! info "現場では"

    Compose は、1台のサーバーの上で、複数のコンテナをまとめて動かす道具です。開発の環境や、小さな本番には向いています。ただ、サーバーが落ちたときにほかのサーバーへ移す、台数を負荷に合わせて変える、といった仕事はしません。それをするのが、次の2つのレッスンの Kubernetes です。
    本番の秘密は、Compose のファイルにも、リポジトリの env のファイルにも書かず、`${DB_PASSWORD:?}` のようにして、実行する環境から渡します。渡し忘れたら起動の前に止まります。

## AIの仕事を確かめよう

```text
開発用と本番用で設定を分けた Docker Compose を書いてください。API は本番で3台にします。DB の起動を待ってから API を起動してください。
```

| 確かめること | どう確かめるか |
|---|---|
| ファイルをコピーで分けていないか | 土台 + 重ねるファイルになっているか。自分の `effective` で重ねた結果を見る |
| 「DB を待つ」が本当に待つ書き方か | `condition: service_healthy` と healthcheck があるか。短い書き方だけなら、実験の「待たない」と同じ |
| 3台とホストのポートがぶつかっていないか | 自分の `port_conflicts` に通す |
| 秘密が書きこまれていないか | `${…:?}` で外から渡しているか |

## レビューしよう　`A01-VIRT-003-R1`

山田さんの計画：`08-virt/03-compose/review/yamada_compose.md`

- 7つの項目のそれぞれで、何が起きるかを、このレッスンで作ったものと測ったことを使って説明してください。
- 直した計画（ファイルの分け方・秘密・起動の順番・台数と入り口・入れかえ方）を書いてください。

## Claudeと答え合わせしよう

```text
A01-VIRT-003-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 環境ごとの違いは、コピーではなく、土台に重ねるファイルで書く。重ねる決まり（値は後ろが勝つ・リストは足す・ports と volumes はキー・command は置きかえ）を知って使う
    - `${VAR:?}` で、渡し忘れた秘密を起動の前に見つける。`.env` はファイルを埋める値、`environment`・`env_file` はコンテナの中の値
    - `depends_on` の短い書き方は「起動した」までしか待たない。仕事ができるまで待つには、ヘルスチェックと `service_healthy`
    - 台数を増やすと、同じ名前に複数の IP が返る。均等に分けるのは呼ぶ側か、間に置くロードバランサの仕事
    - 2台以上で、同じホストのポートは使えない

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `${E-d}` が `d` になる（E は空） | コロンなしは「決まっていないとき」だけ。空でも決まっている |
| 入れ子の `${A:-${B}}` で、閉じかっこがずれる | 最初の `}` ではなく、`${` を数えて対応する `}` を探しているか |
| 重ねると ports が2つずつになる | ports は、同じ指定をキーにして重ねないようにしているか |
| 元の辞書が書きかわる | 後ろの値を入れるとき、写してから入れているか（`copy.deepcopy`） |
| order が無限に回る | どの段にも入れないサービスが残ったら、輪として止めているか |
| `uitho-cmp-` のコンテナやネットワークが残っている | `docker ps -a`・`docker network ls` で探して消す（実験の終わりで自動で消える） |

!!! next "次のレベル"

    次の `A01-VIRT-004` では、Kubernetes の「宣言すると直る」仕組みを、調整のループ（コントローラ）を自分で作って確かめます。
