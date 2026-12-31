---
id: A01-NET-008
title: レビュー：通信の障害（1店だけメニューが届かない）
level: 上級
area: ネットワーク
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  docker: "29"
sources:
  - title: "RFC 1191：Path MTU Discovery"
    url: "https://www.rfc-editor.org/rfc/rfc1191"
  - title: "RFC 2923：TCP Problems with Path MTU Discovery"
    url: "https://www.rfc-editor.org/rfc/rfc2923"
  - title: "RFC 4821：Packetization Layer Path MTU Discovery"
    url: "https://www.rfc-editor.org/rfc/rfc4821"
  - title: "RFC 4890：Recommendations for Filtering ICMPv6 Messages in Firewalls"
    url: "https://www.rfc-editor.org/rfc/rfc4890"
  - title: "Linux カーネルの資料：IP Sysctl（tcp_mtu_probing）"
    url: "https://docs.kernel.org/networking/ip-sysctl.html"
---

# レビュー：通信の障害（1店だけメニューが届かない）

## このページでできるようになること

- 障害を、店・大きさ・時刻などの軸で切り分け、ログを突き合わせて「どこで止まっているか」を絞り込める
- パケットの記録を両端で読み、経路の MTU の問題（ブラックホール）を見つけられる
- 直し方をいくつか試し、それぞれの効き方を測ってくらべられる
- 障害の報告を、事実・原因・対策の点からレビューできる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/08-incident/incident/` | 最初からある。障害のときの記録：レジのログ3店分、サーバーのログ、本店と store007 で記録したパケット |
| `03-net/08-incident/tools/lab.sh` | 最初からある。本店と3つの店のネットワークを、コンテナの中に作る |
| `03-net/08-incident/tools/menu_server.py` | 最初からある。本店のメニューの API |
| `03-net/08-incident/tools/pos_client.py` | 最初からある。店のレジ |
| `03-net/08-incident/review/postmortem.md` | 最初からある（`A01-NET-008-R1`で調べる） |
| `03-net/08-incident/logscan.py` | 自分で作る（`A01-NET-008-H1`） |
| `03-net/08-incident/mtudiag.py` | 自分で作る（`A01-NET-008-H2`） |

## 案件の場面

!!! case "相談　store007 だけ、メニューが更新されない"

    **北村CTOより：**
    今日のお昼から、store007 のレジで、新しいメニューが出ないことがあります。ほかの店は大丈夫です。山田さんが報告を書いてくれましたが、原因がはっきりしません。記録は `incident/` にあります。調べてください。

    **山田さんより：**
    サーバーのログは全部 200 なので、サーバーは正常です。store007 の回線が悪いのだと思います。タイムアウトをのばして、やり直すようにすれば直るはずです。

## まずイメージをつかもう

!!! analogy "例えると"

    トンネルの高さが低い道を、荷物を高く積んだトラックが通ろうとしています。

    - 小さな車は通れる。高く積んだトラックだけが通れない
    - ふつうは、トンネルの前の係の人が「高すぎます、積み直してください」と旗で知らせる
    - 係の人の知らせが運転手に届かないと、運転手は理由がわからないまま、同じ積み方で何度も挑戦する
    - 出発した倉庫の記録には「出荷済み」とだけ残る

    **例えが合わないところ：** ネットワークでは、係の知らせ（ICMP）を捨てているのは、たいてい途中のファイアウォールの設定です。トンネルの係が悪いわけではありません。

![左に低いトンネルがあり、小さな車が通り抜けている。手前には、箱を高く積んだトラックが止まっている。右では、大きな壁の前で、係の人が旗を振っている](img/incident.webp)
<p class="fig-caption">小さい荷物は通るのに、大きい荷物だけが届かない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| TCP の握手 | SYN・SYN-ACK・ACK の 3 つで接続を始める |
| パケットの大きさ | 一度に送れる大きさには上限がある。ふつうの Ethernet では 1,500 バイト |
| ICMP | 届かなかった理由などを知らせる通信。ping もこれを使う |
| 切り分け | うまくいく場合と、だめな場合を比べる。違いから原因を絞る |
| 障害の報告 | 何が起き、なぜ起き、どう直し、次にどう防ぐかを書く |

### 障害を切り分ける

```mermaid
flowchart LR
  A["症状"] --> B{"どの店で？"}
  B --> C{"どの大きさ・<br>どの操作で？"}
  C --> D{"両端のログは<br>一致する？"}
  D --> E{"パケットは<br>どこまで届いた？"}
  E --> F["原因の仮説を<br>試して確かめる"]
```

- 「起きている所」と「起きていない所」をくらべる。違いが原因の手がかり
- 片方のログだけを信じない。サーバーの「成功」は、相手が受け取ったことを意味しない
- パケットは両端で記録する。送った側にあって、受け取った側にないものが、途中で消えたもの

### 経路の MTU

MTU は、1つのリンクで送れる IP パケットの最大の大きさです。イーサネットはふつう1500バイトですが、VPN のようにパケットを包んで送る区間では、包むぶん小さくなります。

![本店からr2aとVPNを通ってstore007へ、r2bとVPNを通ってstore012へ、r2bからVPNなしでstore001へつながる練習用のネットワーク。VPNの部分だけMTUが1380](img/inc-topo.svg)
<p class="fig-caption">練習用のネットワーク。VPN の区間だけ MTU が小さい。</p>

RFC 1191 の経路 MTU 探索（PMTUD）では、送る側は DF（分けないで）のビットを立てて送ります。途中のルーターは、次のリンクに入らない大きさなら捨て、ICMP（type 3 code 4「分けないと通れない」）で、次のリンクの MTU を知らせます。送る側は、それを見て小さく送り直します。

![送る側の1452バイトのパケットはMTU 1380のVPNを通れない。ICMPで知らされれば小さくして送り直すが、ICMPが捨てられると同じ大きさで送り直し続けることを示す図](img/inc-pmtu.svg)
<p class="fig-caption">ICMP は「大きすぎる」を伝える大事な知らせ。</p>

RFC 2923 は、ファイアウォールが ICMP を全部捨てる設定にされていることが多い、と書いています。すると、送る側の大きいパケットは「ブラックホール」に消え、接続は止まってタイムアウトします。IPv6 では、同じ知らせ（Packet Too Big）を、ファイアウォールで捨ててはいけないものに挙げています（RFC 4890）。

!!! question "考えてみよう　`A01-NET-008-Q1`"

    `incident/` のレジのログを見ると、store007 では 1300 バイトのメニューは取れて、1400 バイトから取れません。VPN の区間の MTU は1380です。

    - なぜ、ちょうどこの大きさの間で、成功と失敗が分かれるのでしょうか。IP と TCP のヘッダーの大きさ（ここでは合わせて52バイト）を使って説明してください。
    - store012 も同じ MTU の VPN の向こうにあるのに、なぜ問題が起きないのでしょうか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>MTU | 1つのリンクで送れる IP パケットの最大の大きさ |
| <span class="term-star">★</span>MSS | TCP の1つのパケットに入れる中身の最大の大きさ。SYN で相手に伝える |
| <span class="term-star">★</span>経路 MTU 探索（PMTUD） | ICMP の知らせを受けて、経路を通れる大きさに合わせるしくみ |
| <span class="term-star">★</span>ブラックホール | ICMP が届かず、大きいパケットだけが黙って消える状態 |
| ☆MSS の書きかえ（MSS クランプ） | ルーターが SYN の MSS を小さく書きかえ、最初から小さいパケットで送らせること |
| ☆ポストモーテム | 障害のあとに書く報告。誰かを責めず、事実・原因・再発の防止をまとめる |

## 自分で作ろう　`A01-NET-008-H1`

**作るファイル：** `03-net/08-incident/logscan.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 03-net/08-incident/logscan.py
```

<!-- design:03-net/08-incident/logscan.py -->
| 作るもの | すること |
|---|---|
| `parse_pos(line)` | レジのログの1行を辞書に：`ts`・`store`・`req`・`size`（`size=` の数）・`result`（`ok`・`timeout`・`error`）・`status`・`bytes`（整数）・`ms`・`after`（`5.0s` → `5.0`）。ないものは `None`。読めない行は `None` |
| `parse_server(line)` | サーバーのログ（1行の JSON）を辞書に。読めなければ `None` |
| `load(lines, parser)` | 空の行と `None` を除いて、辞書のリストにする |
| `join(pos, server)` | リクエスト番号（`req`）で突き合わせ、`req`・`store`・`size`・`client`（レジの `result`）・`server_status`・`server_ms` のリスト（レジのログの順）。サーバーに記録がなければ、サーバーの2つは `None` |
| `silent_failures(joined)` | サーバーは 2xx と記録したのに、レジは `ok` でなかったもの |
| `by_store_size(joined)` | `{店: {大きさ: [成功の数, 失敗の数]}}` |
| `threshold(joined, store)` | `{"max_ok": 失敗した最小の大きさより小さい中で、いつも成功した最大の大きさ, "min_fail": 一度でも失敗した最小の大きさ}`。なければ `None` |
<!-- /design -->

```bash
python check.py A01-NET-008-H1
```

できたら、`incident/` のログで、店ごと・大きさごとの表を作ってみましょう。

## 自分で作ろう　`A01-NET-008-H2`

**作るファイル：** `03-net/08-incident/mtudiag.py`

<!-- design:03-net/08-incident/mtudiag.py -->
| 作るもの | すること |
|---|---|
| `read_frames(path)` | pcap の全部の記録を `[(時刻の秒, 記録されたバイト列, もとの長さ)]` で。マイクロ秒とナノ秒、両方のバイトの並びに対応。pcap でない、Ethernet でない、は `ValueError` |
| `tcp_mss(opts)` | TCP のオプションのバイト列から MSS（種類2、長さ4）を探す。種類0で終わり、種類1は1バイト。なければ `None` |
| `parse(frame)` | Ethernet の IPv4 を辞書に。共通：`src`・`dst`・`df`・`total`（IP の全体の長さ）・`proto`（`"tcp"`・`"icmp"`、ほかは番号）。TCP：`sport`・`dport`・`seq`・`flags`（S・F・R・P・A の順の文字列）・`payload`（中身の長さ）・`mss`（SYN のときだけ。ほかは `None`）。ICMP：`type`・`code`・`mtu`（type 3 code 4 のときの次の MTU、ほかは `None`）・`orig_dst`（中に入っている元のパケットの宛先）。IPv4 でなければ `None` |
| `diagnose(packets, server_port=8080)` | `client_mss`・`server_mss`（最初の SYN・SYN-ACK の MSS）、`max_server_total`（サーバーが送った中身のあるパケットの、IP の最大の長さ）、`retrans`（サーバーが送った中身のあるパケットのうち、同じ (宛先ポート, seq) の2回目以降の数）、`retrans_max_total`、`ptb`（ICMP で知らされた MTU の、重なりのない小さい順のリスト）、`verdict`（`ptb` があれば `"pmtu"`、なくて `retrans_max_total` が1400以上なら `"blackhole"`、ほかは `"ok"`） |
<!-- /design -->

```bash
python check.py A01-NET-008-H2
```

できたら、`incident/hq-a0.pcap`（本店で記録）と `incident/store007-e0.pcap`（店で記録）を診断して、くらべましょう。

## 測ってみよう

### 自分で障害を起こす

コンテナの中に、本店・ルーター・3つの店のネットワークを作り、障害を再現します。ネットワーク名前空間を作るので、`--privileged` を付けて動かします（コンテナを閉じれば全部消えます）。

```bash title="一般形"
ip netns exec 名前空間 コマンド   # ネットワーク名前空間の中で、コマンドを動かす
```

```bash
docker run --rm -it --privileged -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/03-net/08-incident && mkdir -p out
sh tools/lab.sh up
ip netns exec hq python3 tools/menu_server.py 8080 out/server.log &
ip netns exec store007 python3 tools/pos_client.py 10.0.1.10 store-007 out/pos-007.log 9 5
ip netns exec store012 python3 tools/pos_client.py 10.0.2.10 store-012 out/pos-012.log 9 5
```

`incident/` の記録は、この手順で取ったものです。サーバーのログでは、store007 の18件が全部 200、書き終えるまで1ミリ秒もかかっていませんでした。レジのログでは、そのうち10件がタイムアウトでした。

### 本店で記録したパケット

![1400バイトのメニューで、1452バイトのパケットが0.0、0.2、0.6、1.5、3.1、6.4、13.3、26.6秒に送り直され、レジは5秒であきらめて閉じたことを示す図](img/inc-capture.svg)
<p class="fig-caption">同じパケットを、待つ時間を倍にしながら送り直している。</p>

- 本店の記録には、同じ seq の1452バイトのパケットが、何度も出てきました（全部で68回の送り直し）。ICMP は1つもありませんでした
- store007 の記録では、届いたパケットの最大は1352バイトでした。大きいパケットは、1つも店に届いていません
- 送り直しの間隔は、だいたい倍ずつのびました。RFC 6298 では、送り直しの時計が切れるたびに、待つ時間を2倍にします
- 本店の記録には、7292バイトのような、MTU より大きい塊も出てきます。Linux が、まとめて渡して、あとで分ける機能を使っているためで、線の上を流れる大きさとは違います

### 直し方をくらべる

`tools/lab.sh` で設定を変え、store007 がメニューを受け取るまでの時間を測りました（60秒であきらめる）。

```bash
sh tools/lab.sh icmp on       # r2a が ICMP を通す
sh tools/lab.sh mss 1340      # store007 が SYN で伝える MSS を1340に
sh tools/lab.sh probe on      # 本店の TCP が、自分で MTU を探る
```

![直し方ごとの受け取るまでの時間。そのままでは1400バイト以上が60秒で失敗。ICMPを通すかMSSを1340にすると約10ミリ秒。本店がMTUを探ると3〜6秒かかって成功](img/inc-fix.svg)
<p class="fig-caption">原因を直すと、一瞬で届く。</p>

| 設定 | 1300バイト | 1400バイト | 6000バイト | 80000バイト |
|---|---|---|---|---|
| そのまま（ICMP を捨てる） | 0.03秒 | 失敗（60秒） | 失敗 | 失敗 |
| ICMP を通す | 0.02秒 | 0.01秒 | 0.01秒 | 0.01秒 |
| 店の MSS を1340に | 0.01秒 | 0.01秒 | 0.01秒 | 0.01秒 |
| 本店が MTU を探る | 0.01秒 | 3.2秒 | 3.2秒 | 6.5秒 |

- ICMP を通すと、本店は経路の MTU を覚えました。`ip route get 10.7.0.2` で `mtu 1380`（599秒で忘れる）と出ます
- 本店が MTU を探る設定（`tcp_mtu_probing=1`）は、ICMP が来なくても、ブラックホールに気づいてから小さく送ります（RFC 4821 の考え方）。届きはしますが、毎回数秒かかりました
- タイムアウトをのばしても、そのままの設定では60秒たっても届きませんでした

!!! question "考えてみよう　`A01-NET-008-Q2`"

    - サーバーのログが「200、1ミリ秒未満」なのに、レジが受け取れていないのはなぜですか。サーバーのログで、この種類の障害に気づくには、何を記録すればよいでしょうか。
    - 3つの直し方（ICMP を通す・MSS を書きかえる・TCP が MTU を探る）は、どれを、どの順に入れますか。

!!! info "現場では"

    VPN やトンネル、PPPoE の回線の区間では、MTU が小さくなります。ルーターで MSS を書きかえる設定（MSS クランプ）を入れるのが一般的です。ICMP を「危ないから全部捨てる」設定は、この障害の典型的な原因です。必要な ICMP（IPv4 の type 3 code 4、IPv6 の Packet Too Big）は通します。
    障害のあとの報告（ポストモーテム）では、誰がやったかではなく、なぜその設定が入り、なぜ気づけなかったかを書きます。

## AIの仕事を確かめよう

```text
一部の店だけ、大きいデータの取得がタイムアウトします。サーバーのログは正常です。原因は何でしょうか。
```

| 確かめること | どう確かめるか |
|---|---|
| 切り分けの手順を示しているか | 店・大きさ・両端のログ・両端のパケット、の順に絞り込むことを勧めているか |
| MTU の可能性に触れているか | 「小さいものは通る、大きいものだけ止まる」から、経路の MTU と ICMP を疑っているか |
| 確かめ方が具体的か | `ping -M do -s 1400` のような、大きさを変えた確かめ方や、パケットの記録を勧めているか |
| 実際に | 勧められた確かめ方を、`tools/lab.sh` のネットワークで試して、原因にたどり着けるか |

## レビューしよう　`A01-NET-008-R1`

山田さんの障害の報告：`03-net/08-incident/review/postmortem.md`

- 事実と推測が混ざっているところを見つけてください。`incident/` の記録で、確かめられることと、確かめられないことを分けてください。
- 対策（タイムアウトを60秒に、3回やり直す）で直るかを、`tools/lab.sh` のネットワークで確かめてください。
- 報告の書き方（「担当」の書き方を含めて）の問題を指摘し、直した報告を書いてください。

## Claudeと答え合わせしよう

```text
A01-NET-008-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 障害は「起きている所」と「起きていない所」をくらべて切り分ける。片方のログだけを信じない
    - 小さいものは通るのに大きいものだけ止まるなら、経路の MTU と ICMP を疑う
    - パケットは両端で記録する。送った側にあって、受け取った側にないものが、途中で消えたもの
    - 原因を直す（必要な ICMP を通す、MSS を書きかえる）。タイムアウトやり直しでは直らない。報告は人を責めず、しくみを直す

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `lab.sh up` で `Operation not permitted` | `docker run` に `--privileged` を付けたか |
| `lab.sh up` で `File exists` | 前に作ったものが残っている。`sh tools/lab.sh down` してから作り直す |
| ICMP を通したのに、まだ失敗する | 本店が前の失敗を覚えていることがある。`lab.sh` は設定を変えるたびに `ip route flush cache` する |
| `parse` で、ICMP の `orig_dst` がずれる | ICMP のヘッダー（8バイト）のあとに、元の IP ヘッダーが入っている |
| pcap の時刻がおかしい | マイクロ秒とナノ秒の pcap を、最初の4バイトで見分けているか |
| 本店の記録で、MTU より大きいパケットがある | Linux がまとめて扱う機能のため。線の上を流れる大きさは、受け取った側の記録で確かめる |

!!! next "次のレベル"

    これで03章は終わりです。次の章（06 Web）では、ブラウザの表示のしくみ、HTTP のキャッシュ、ログインのしくみなどを、測りながら深く見ていきます。
