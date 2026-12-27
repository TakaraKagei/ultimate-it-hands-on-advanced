---
id: A01-VIRT-004
title: Kubernetesの中身（「宣言すると直る」の仕組み）
level: 上級
area: コンテナ
required: true
time_min: 180
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-26
versions:
  docker: "29"
  python: "3.14"
sources:
  - title: "Kubernetes 文書：Controllers"
    url: "https://kubernetes.io/docs/concepts/architecture/controller/"
  - title: "Kubernetes 文書：Kubernetes API Concepts（resourceVersion・watch・409・410）"
    url: "https://kubernetes.io/docs/reference/using-api/api-concepts/"
  - title: "Kubernetes 文書：Labels and Selectors"
    url: "https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/"
  - title: "Kubernetes 文書：ReplicaSet"
    url: "https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/"
  - title: "Kubernetes 文書：Deployments（maxSurge・maxUnavailable）"
    url: "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/"
  - title: "Kubernetes 文書：Pod Lifecycle（再起動の待ち時間）"
    url: "https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/"
---

# Kubernetesの中身（「宣言すると直る」の仕組み）

## このページでできるようになること

- 「望む状態を書くと、Kubernetes が直してくれる」を、調整のループ（コントローラ）を自分で作って説明できる
- API サーバーの版（resourceVersion）・見張り（watch）・ラベルセレクタの決まりを、小さな API サーバーを作って確かめられる
- レプリカセットの調整・ローリングアップデートの手順・再起動の待ち時間を計算し、本物の docker のコンテナで測った結果と結びつけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `08-virt/04-controller/app/server.py` | 最初からある。Pod の中身のつもりの小さなサーバー（版を返す） |
| `08-virt/04-controller/tools/kube_lab.py` | 最初からある。小さなコントローラで、本物のコンテナを望む数に保つ実験 |
| `08-virt/04-controller/review/yamada_k8s.md` | 最初からある（`A01-VIRT-004-R1`で調べる） |
| `08-virt/04-controller/apiserver.py` | 自分で作る（`A01-VIRT-004-H1`） |
| `08-virt/04-controller/controller.py` | 自分で作る（`A01-VIRT-004-H2`） |

## 案件の場面

!!! case "相談　Kubernetes に移したら、勝手に直るんですよね？"

    **山田さんより：**
    Kubernetes にすれば、Pod が落ちても勝手に直ると聞きました。Pod を3つ作っておけば安心ですよね。

    **白石さん（SRE）より：**
    「勝手に直る」のは、誰かが見張って直しているからです。誰が、何を見て、どう直しているかを知らないと、直らない作り方をしてしまいます。

    **北村CTOより：**
    コントローラを自分で作ってみましょう。Kubernetes の中身は、驚くほど単純なループです。

## まずイメージをつかもう

!!! analogy "例えると"

    カウンターに「カップは3つ」と書いたカードが貼ってあります（望む状態）。係が1人、ずっとカウンターのまわりを回っています。

    - 係は、カップの数を数えて、カードと比べる（今の状態と望む状態を比べる）
    - 2つしかなければ1つ置き、4つあれば1つ下げる
    - 「割れた」という知らせを待つのではなく、回るたびに数える。だから、知らせを聞きのがしても、次に回ったときに気づく

    Kubernetes の文書も、部屋の温度を保つサーモスタットを、調整のループの例にあげています。

    **例えが合わないところ：** 本物の Kubernetes には、Pod・レプリカセット・Deployment・ノードなど、係（コントローラ）がたくさんいます。それぞれが自分の担当のものだけを見て、同じ API サーバーを通して協力します。

![カウンターの受け皿に、カップが2つだけのっている。床には割れたカップがあり、輪の道を回る係が新しいカップを運んでいる。壁には、カップ3つの絵のカードと、丸い温度計の目盛りがある](img/controller.webp)
<p class="fig-caption">知らせを待たずに、回るたびに数えて直す。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| コントロールプレーン | API サーバー（すべての読み書きの入り口）・etcd（状態を保存する）・スケジューラ（Pod を置くノードを決める）・コントローラマネージャー（たくさんのコントローラを動かす） |
| ノード | kubelet（そのノードの Pod のコンテナを動かし、状態を報告する）・kube-proxy（Service への通信を振り分ける）・コンテナのランタイム |
| オブジェクト | Pod（いっしょに動くコンテナのまとまり）・ReplicaSet（Pod の数を保つ）・Deployment（ReplicaSet を替えて版を上げる）・Service（Pod の集まりへの入り口）・Namespace（名前の区切り） |
| spec と status | spec は人が書く「望む状態」、status はコントローラや kubelet が書く「今の状態」 |
| ラベルとセレクタ | オブジェクトにラベル（`app=web`）を付け、セレクタで選ぶ。ReplicaSet も Service も、セレクタで自分の Pod を見つける |

### コントローラは、ループ

![望む状態と今の状態を比べて差を出し、Podを作るか消すかして、その結果をまた今の状態として比べる、くり返しの図](img/ctrl-loop.svg)
<p class="fig-caption">「宣言する」とは、望む状態を API サーバーに書くこと。直すのは、それを見張るコントローラ。</p>

Kubernetes の文書では、コントローラは「クラスターの状態を見張る調整のループ」で、今の状態を望む状態に近づけるもの、と説明されています。大事なのは、出来事（「Pod が消えた」）ではなく、状態（「今いくつあるか」）を見て判断することです。出来事は、接続が切れれば届きません。状態は、いつ見ても分かります。

### API サーバーの決まり

- **resourceVersion**：オブジェクトの版を表す文字列。更新のときに、読んだときの版を付けて送る。そのあいだに誰かが更新していたら、API サーバーは `409 Conflict` を返す（楽観的な排他）。読み直してからやり直す
- **watch**：ある版から後の出来事（追加・変更・削除）を受け取る。版が古すぎて出来事が残っていなければ `410 Gone`。そのときは一覧（list）を取り直して、新しい版から見張り直す
- **ラベルセレクタ**：`=`・`==`・`!=`（等しい・等しくない）と、`in`・`notin`・キーがあるか（`team`・`!team`）。カンマは「かつ」

### レプリカセットと Deployment

- **レプリカセット**：セレクタに合う Pod を数え、足りなければ作り、多ければ消す。持ち主（ownerReference）のない Pod でセレクタに合うものは、引き取る
- **消す順番**：Pending の Pod → 自分の Pod が多いノードの Pod → 新しい Pod（文書では、この間に pod-deletion-cost も入る）
- **Deployment のローリングアップデート**：新しいレプリカセットを増やし、古いものを減らす。`maxSurge`（望む数より多くてよい数。割合は切り上げ）と `maxUnavailable`（望む数より少なくてよい数。割合は切り捨て）。既定はどちらも 25% で、両方を 0 にはできない
- **再起動の待ち時間**：落ちたコンテナは、10 秒・20 秒・40 秒…と倍にしながら待って再起動し、待ち時間は 5 分で止まる。これが CrashLoopBackOff と表示される状態

!!! question "考えてみよう　`A01-VIRT-004-Q1`"

    - 山田さんは「Pod が消えたという知らせが来たら1つ作る」スクリプトを考えました。実験の「出来事だけ」のコントローラの結果を使って、何が起きるかを説明してください。どう作りかえますか。
    - 2つのコントローラが、同じ Deployment を同時に読んで、それぞれ別のところを書きかえて保存しました。resourceVersion がなかったら何が起きますか。409 Conflict を受け取ったら、どうするのが正しいですか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>コントローラ | 望む状態と今の状態を比べ、差を埋める動きをくり返すプログラム |
| <span class="term-star">★</span>宣言的 | 手順ではなく、望む状態を書くやり方。手順はコントローラが決める |
| <span class="term-star">★</span>ローリングアップデート | 古い版を少しずつ新しい版に入れかえ、止めずに版を上げるやり方 |
| ☆レベルトリガー | 出来事ではなく、今の状態を見て動くこと |
| ☆楽観的な排他 | 読んだときの版を付けて更新し、そのあいだに変わっていたら失敗にするやり方 |
| ☆CrashLoopBackOff | コンテナが落ち続け、再起動の前に待たされている状態 |

## 自分で作ろう　`A01-VIRT-004-H1`

**作るファイル：** `08-virt/04-controller/apiserver.py`（作業フォルダ`1-workspace`の中）

オブジェクトは `{"kind", "metadata": {"name", "labels", …}, …}` の辞書です。kind と name で1つに決まります。

<!-- design:08-virt/04-controller/apiserver.py -->
| 作るもの | すること |
|---|---|
| `parse_selector(selector)`・`match(selector, labels)` | 上の決まりのセレクタを `[(key, op, values)]` に（op は `=`・`!=`・`in`・`notin`・`exists`・`!exists`。`==` は `=`）。全部の条件に合えば True。`!=` と `notin` は、キーがなくても合う。空のセレクタは全部に合う |
| `Conflict`・`Gone`・`NotFound`・`AlreadyExists` | 例外（409・410・404・同じ名前） |
| `Store().create(obj)`・`get(kind, name)`・`delete(kind, name)` | 作るたびに版（1 から増える数の文字列）を付けて返す。uid も付ける。返すもの・get で返すものは写し |
| `update(obj)` | obj の `metadata.resourceVersion` が今の版と違えば Conflict。同じなら保存して新しい版を付ける（uid は変えない） |
| `list(kind, selector=None)` | `(名前の順のリスト, 今の版の文字列)` |
| `watch(kind, since)`・`compact(keep)` | since の版より後の、その kind の出来事 `[{"type": "ADDED"/"MODIFIED"/"DELETED", "object"}]`。compact で新しい keep 個だけ残し、消えた出来事が要る since なら Gone |
<!-- /design -->

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
python check.py A01-VIRT-004-H1
```

## 自分で作ろう　`A01-VIRT-004-H2`

**作るファイル：** `08-virt/04-controller/controller.py`（H1 の `match` を使う）

<!-- design:08-virt/04-controller/controller.py -->
| 作るもの | すること |
|---|---|
| `reconcile(rs, pods)` | rs は `{"name", "replicas", "selector"}`、pods は `{"name", "labels", "owner", "phase", "node", "created", "deleting"}` のリスト。`{"adopt": [名前], "create": 数, "delete": [名前]}` を返す。持ち主のいない合う Pod は引き取り、消している途中とほかの持ち主の Pod は数えない。消す順番は Pending → 自分の Pod が多いノード → 新しい（created が大きい）→ 名前 |
| `resolve(value, desired, up)` | `"25%"` か数を台数に。割合は up なら切り上げ、そうでなければ切り捨て |
| `rollout_plan(desired, max_surge="25%", max_unavailable="25%")` | `(古い台数, 新しい台数)` の手順のリスト（最初は `(desired, 0)`）。新しい Pod はすぐ準備ができるとして、毎回まず新しい版を増やせるだけ増やし（合計 ≤ desired + surge）、次に古い版を減らせるだけ減らす（合計 ≥ desired − unavailable）。両方 0 なら ValueError |
| `backoff(restarts, base=10, cap=300)`・`crash_timeline(n, run_seconds=0)` | 待つ秒数（0 回目は 0、そのあと 10・20・40…、300 で止まる）・毎回 run_seconds 動いて落ちるとき、n 回の起動の時刻 |
<!-- /design -->

```bash
python check.py A01-VIRT-004-H2
```

## 測ってみよう

```bash
python 08-virt/04-controller/tools/kube_lab.py
```

Kubernetes の代わりに、0.5 秒ごとに回る小さなコントローラ（`kube_lab.py` の中の Level）で、本物の docker のコンテナを望む数に保ちます。使うのは手元の `python:3.14-slim` だけで、ポートは開けません。名前は `uitho-k8s-` で始まり、最後に全部消します。

| 試したこと | 結果 |
|---|---|
| 望む数を 3 にする（0 台から） | 0.36 秒で 3 台 |
| 1 台を `docker kill` で強制終了 | 0.65 秒で、別の新しい 1 台を入れて 3 台に戻った |
| 望む数を 3 → 5、5 → 2 | 0.85 秒・0.78 秒（減らすときは新しいものから止めた） |
| 出来事だけに反応するコントローラ（`docker events` の die を見て1つ作る） | 接続しているあいだは 0.36 秒で直った |
| その見張りの接続を切り、そのあいだに1台を強制終了してから、つなぎ直す | 5 秒たっても 2 台のまま。同じ状態を Level に任せると 0.21 秒で 3 台 |
| v1 の 3 台を v2 に替える：ローリング（1台足して、準備ができてから1台止める） | 5.97 秒。0.05 秒ごとの要求の失敗 0 回。途中は v1 と v2 が交互に返った |
| 同じことを、全部消してから作る（Recreate） | 2.28 秒。失敗 14 回 |

![状態を見るループは、強制終了の0.65秒後に3台へ戻した。見張りが切れたあいだに落ちた1台は、出来事だけのコントローラでは5秒後も直らなかった](img/ctrl-heal.svg)
<p class="fig-caption">出来事は聞きのがす。状態は、次に見れば分かる。</p>

![4台をmaxSurge 25%・maxUnavailable 25%で入れかえる手順。合計は3台から5台のあいだに保たれる。右は測った結果で、ローリングは失敗0回、全部消して作ると失敗14回](img/ctrl-rollout.svg)
<p class="fig-caption">ローリングは遅いが止まらない。そのかわり、しばらく2つの版が同時に動く。</p>

!!! question "考えてみよう　`A01-VIRT-004-Q2`"

    - ローリングアップデートの途中、v1 と v2 が交互に返りました。v2 で DB の列の名前を変えていたら、何が起きますか。どう版を上げれば、安全に入れかえられますか。
    - 起動して2秒で落ちるアプリが、CrashLoopBackOff になりました。7回目の起動はいつごろですか（自分の `crash_timeline` で計算）。「Pod を消して作り直せばすぐ動く」と言えるのはなぜですか。それで直りますか。

!!! info "現場では"

    本物のコントローラは、client-go などのライブラリの informer（list と watch で手元に写しを持つ仕組み）と、処理待ちの列（同じオブジェクトを何度も入れてもまとまる）を使って書きます。中身は、このレッスンと同じ「list → watch → 比べる → 動く → 失敗したらやり直す」です。
    自分の会社のための仕組みを、カスタムリソースとコントローラ（オペレーター）で作ることもあります。そのときも、出来事ではなく状態を見ること、何度動いても同じ結果になること（冪等）が大事です。

## AIの仕事を確かめよう

```text
Kubernetes で、Pod が落ちたら自動で作り直す仕組みを Python で書いてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 出来事だけに反応していないか | 見張りが切れたとき・プログラムを再起動したときに、取りこぼしを直せるか。実験の Edge と同じ作りになっていないか |
| 更新で 409 を受け取ったときの扱い | 読み直してやり直すか。強制で上書きしていないか |
| 410 Gone を受け取ったときの扱い | 一覧を取り直してから見張り直すか |
| そもそも作る必要があるか | Deployment（レプリカセット）がすでにしていることを、二重に作っていないか |

## レビューしよう　`A01-VIRT-004-R1`

山田さんの計画：`08-virt/04-controller/review/yamada_k8s.md`

- 7つの項目のそれぞれで、何が起きるかを、このレッスンで作ったものと測ったことを使って説明してください。
- 直した計画を書いてください。

## Claudeと答え合わせしよう

```text
A01-VIRT-004-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 「宣言すると直る」は、望む状態を API サーバーに書き、コントローラがそれと今の状態を比べて、差を埋め続けること
    - コントローラは出来事ではなく状態を見る。出来事は、接続が切れれば届かない
    - 更新は読んだときの版を付けて送る。409 なら読み直してやり直す。410 なら一覧から取り直す
    - ローリングアップデートは maxSurge と maxUnavailable の範囲で入れかえる。途中は2つの版が同時に動く
    - CrashLoopBackOff は落ち続けている印。待ち時間は 5 分まで延びる。原因を直さなければ、作り直しても同じ

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `env in (a, b)` のカンマで、条件が分かれてしまう | かっこの中のカンマでは分けていないか |
| `!=` の条件で、キーのない Pod が外れる | `!=` と `notin` は、キーがなくても合う |
| watch で、ほかの kind の出来事まで返る | kind で絞っているか |
| rollout_plan が終わらない | 増やす・減らすのどちらもできない手順になっていないか（両方 0 は ValueError） |
| 割合の台数が合わない | maxSurge は切り上げ、maxUnavailable は切り捨て |
| `uitho-k8s-` のコンテナが残っている | `docker ps -a --filter label=uitho-k8s-rs` で探して消す（実験の終わりで自動で消える） |

!!! next "次のレベル"

    次の `A01-VIRT-005` では、本物の Kubernetes の道具（Ingress・HPA・ConfigMap と Secret・Helm）を使い、アクセスの山に耐える構成を作ります。
