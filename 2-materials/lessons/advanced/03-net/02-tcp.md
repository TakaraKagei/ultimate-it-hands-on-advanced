---
id: A01-NET-002
title: TCPの流量と輻輳（遠い店だけ遅い）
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
  - title: "RFC 5681：TCP Congestion Control"
    url: "https://www.rfc-editor.org/rfc/rfc5681"
  - title: "RFC 6928：Increasing TCP's Initial Window"
    url: "https://www.rfc-editor.org/rfc/rfc6928"
  - title: "RFC 9438：CUBIC for Fast and Long-Distance Networks"
    url: "https://www.rfc-editor.org/rfc/rfc9438"
  - title: "Linux man-pages：tcp(7)"
    url: "https://man7.org/linux/man-pages/man7/tcp.7.html"
  - title: "Linux man-pages：socket(7)"
    url: "https://man7.org/linux/man-pages/man7/socket.7.html"
---

# TCPの流量と輻輳（遠い店だけ遅い）

## このページでできるようになること

- 帯域と遅延の積（BDP）と、スロースタートを使って、転送にかかる時間を見積もれる
- Linux の `TCP_INFO` を読む道具を作り、送っている途中の cwnd や RTT を観察できる
- 受信バッファ・損失・輻輳制御の方式が、速さにどう効くかを測って説明できる
- 「回線が細いから遅い」という思いこみを、見積もりと測定で確かめられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/02-tcp/tools/bulk.py` | 最初からある。大きなデータを送る・受け取る |
| `03-net/02-tcp/tools/netem.sh` | 最初からある。遅延・帯域・損失を入れる |
| `03-net/02-tcp/tools/image_server.py` | 最初からある。練習用の画像のサーバー |
| `03-net/02-tcp/review/sync_images.py` | 最初からある（`A01-NET-002-R1`で調べる） |
| `03-net/02-tcp/tcpinfo.py` | 自分で作る（`A01-NET-002-H1`） |
| `03-net/02-tcp/tcpmodel.py` | 自分で作る（`A01-NET-002-H2`） |

前のレッスン（`A01-NET-001`）では、パケットが落ちたときに何が起きるかを見ました。このレッスンでは、落ちなくても遅い理由を見ます。

## 案件の場面

!!! case "相談　遠い店だけ、画像の取得が遅い"

    **山田さんより：**
    毎朝、メニューの画像50枚（10MB）を店に配っています。近い店は数秒で終わるのに、遠い店（往復150ミリ秒）だけ50秒近くかかります。遠い店の回線が細いのだと思います。回線を50Mbpsから200Mbpsに変えましょう。月に1万円ほど上がります。

    **北村CTOより：**
    50Mbps なら、10MB は計算では2秒もかかりません。回線の太さではなく、遠さ（往復の時間）が効いていそうです。お金を使う前に、TCP がどう送っているかを測ってみましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    倉庫から遠い店まで、長い管がつながっています。倉庫の人は、店から「受け取ったよ」の紙飛行機が届くまで、決まった数の箱しか管に入れられません（ウィンドウ）。

    - 管が長い（遅延が大きい）と、紙飛行機が戻るまで時間がかかる。そのあいだ、管にはすき間ができる
    - 管を満たすには、太さ × 長さ（BDP）の分だけ、返事を待たずに送り続ける必要がある
    - 管を太くしても、決まった数しか入れないなら、すき間が増えるだけ

    **例えが合わないところ：** 本物の TCP は、入れてよい数を、返事が来るたびに少しずつ増やします（スロースタート）。箱が落ちたら、数を減らします（輻輳制御）。

![倉庫から遠くの店まで、長い透明な管がのびている。管の中を箱が流れ、店の人は紙飛行機で返事を返している。倉庫の人は、返事が来るまで次の箱を手に持って待っている](img/pipe.webp)
<p class="fig-caption">返事を待つ間、管にはすき間ができる。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 帯域 | 1 秒に送れる量（例：100 Mbps）。道路の幅 |
| 遅延（RTT） | 1 往復にかかる時間。道路の長さ |
| TCP の確認応答 | 送ったデータに、受け手が「ここまで届いた」と返す。返事を待たないで送れる量は、決まっている |
| 混み合い | 道が混むと、ルーターがパケットを捨てる。捨てられたら送り直す |
| ビットとバイト | 通信の速さはビットで数える。ファイルの大きさはバイト。8 ビットで 1 バイト |

### ウィンドウと BDP

TCP は、返事（ACK）を待たずに送ってよい量を決めて送ります。その上限は、2つの小さいほうです。

| 名前 | 決める側 | 意味 |
|---|---|---|
| 受信ウィンドウ（rwnd） | 受ける側 | 「まだこれだけ受け取れる」。受信バッファの空き |
| 輻輳ウィンドウ（cwnd） | 送る側 | 「回線をこれだけ使ってよさそう」。送る側の見積もり |

1往復で送れるのがウィンドウの分なので、速さの上限は「ウィンドウ ÷ 往復の時間」です。回線を満たすには、ウィンドウが **BDP（帯域 × 往復の時間）** 以上必要です。

![回線を管にたとえ、ウィンドウがBDPより小さいと管にすき間ができ、BDP以上なら管が満たされることを示す図](img/tcp-bdp.svg)
<p class="fig-caption">100Mbps・往復100ミリ秒の BDP は1.25MB。</p>

socket(7) の資料によると、`SO_RCVBUF` で受信バッファを決めると、カーネルはその値を2倍にします（管理の分の余裕のため）。

### スロースタートと輻輳制御

RFC 5681 によると、cwnd が ssthresh より小さいときはスロースタート、大きいときは輻輳回避を使います。スロースタートでは、ACK を1つ受け取るたびに、cwnd を最大1セグメント分増やします。1往復でおよそ2倍になる計算です。

- 最初の cwnd（初期ウィンドウ）は、RFC 6928 で、最大10セグメント程度（`min(10*MSS, max(2*MSS, 14600))`）とされている
- 損失に気づくと、cwnd を減らし、ゆっくり増やし直す
- Linux の標準の方式は CUBIC。RFC 9438 によると、CUBIC は、ウィンドウの増え方に、直線ではなく三次関数を使う

### TCP_INFO

Linux では、`getsockopt(IPPROTO_TCP, TCP_INFO)` で、つながっている TCP の様子をバイト列で読めます。形は Linux のヘッダー（`/usr/include/linux/tcp.h` の `struct tcp_info`）で決まっています。最初の8バイトは1バイトずつの値（状態など）、そのあとは4バイトと8バイトの数が並びます。

| 位置 | 形 | 名前 | 意味 |
|---|---|---|---|
| 0 | u8 | state | 接続の状態（1は ESTABLISHED） |
| 1 | u8 | ca_state | 輻輳の状態（0 Open・3 Recovery・4 Loss など） |
| 8 | u32 | rto | 送り直しのタイマー（マイクロ秒） |
| 16 | u32 | snd_mss | 1セグメントの大きさ |
| 68 | u32 | rtt | なめらかにした RTT（マイクロ秒） |
| 76・80 | u32 | snd_ssthresh・snd_cwnd | ssthresh と cwnd（セグメントの数） |
| 100 | u32 | total_retrans | 送り直した合計 |
| 120 | u64 | bytes_acked | 返事をもらったバイト数 |
| 168・176・184 | u64 | busy・rwnd_limited・sndbuf_limited | 送っていた時間と、受信ウィンドウ・送信バッファで止められた時間（マイクロ秒） |

!!! question "考えてみよう　`A01-NET-002-Q1`"

    - 下り100Mbps の回線で、100KB を新しい接続で受け取ります。往復10ミリ秒と200ミリ秒では、かかる時間は何倍違うと思いますか。
    - 往復150ミリ秒の店で、受信バッファを64KB に固定すると、速さの上限は何Mbps くらいでしょう。回線を200Mbps にすると、変わりますか。

    予想してから、「測ってみよう」を見てください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>BDP | 帯域 × 往復の時間。回線を満たすのに必要な、送ったまま待てる量 |
| <span class="term-star">★</span>ウィンドウ | 返事を待たずに送ってよい量。rwnd と cwnd の小さいほう |
| <span class="term-star">★</span>スロースタート | cwnd を、往復ごとにおよそ2倍にして、回線の太さを探るしくみ |
| <span class="term-star">★</span>輻輳制御 | 損失や遅延の増え方から、送る量を調べて減らすしくみ |
| ☆CUBIC | Linux などで標準の輻輳制御。三次関数で cwnd を増やす |
| ☆TIME_WAIT | 閉じたあと、しばらく接続の情報を残しておく状態 |

## 自分で作ろう　`A01-NET-002-H1`

**作るファイル：** `03-net/02-tcp/tcpinfo.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 03-net/02-tcp/tcpinfo.py
```

<!-- design:03-net/02-tcp/tcpinfo.py -->
| 作るもの | すること |
|---|---|
| `parse(raw)` | TCP_INFO のバイト列（232バイト以上）を辞書にする。短ければ `ValueError` |
| 辞書の中身 | `state`（`"ESTABLISHED"` など）・`ca_state`（`"Open"` など）・`rto_us`・`snd_mss`・`unacked`・`lost`・`retrans`・`rtt_us`・`rttvar_us`・`snd_ssthresh`・`snd_cwnd`・`total_retrans`・`bytes_acked`・`min_rtt_us`（148）・`delivery_rate`（160）・`busy_us`・`rwnd_limited_us`・`sndbuf_limited_us`・`snd_wnd`（228） |
| 足す値 | `cwnd_bytes`（`snd_cwnd × snd_mss`）・`ssthresh_infinite`（`snd_ssthresh` が `0x7FFFFFFF` 以上なら True。まだ損失がない） |
| `get(sock)` | `sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 256)` を `parse` する（Linux だけ） |
| `limited_by(info)` | `{"rwnd": rwnd_limited ÷ busy, "sndbuf": sndbuf_limited ÷ busy}`。busy が0なら両方0 |
<!-- /design -->

ヒント：`struct.unpack_from("<I", raw, 80)` で、80バイト目からの4バイトを読めます（Linux の実験室は、小さい桁が先の並び）。表にない位置は、`/usr/include/linux/tcp.h` を数えて確かめましょう（コンテナの中で `less /usr/include/linux/tcp.h`）。

```bash
python check.py A01-NET-002-H1
```

できたら、コンテナの中で、送っている途中の cwnd を記録します。`tools/bulk.py` は、同じフォルダの `tcpinfo.py` を使って記録します。

```bash
docker run --rm -it --cap-add NET_ADMIN -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/03-net/02-tcp
sh tools/netem.sh 100 100mbit 0
python3 tools/bulk.py serve 9000 trace.jsonl &
python3 tools/bulk.py get 9000 20000000
python3 -c "
import json
s = json.loads(open('trace.jsonl').read().splitlines()[-1])['samples']
for x in s[::40]: print(round(x['t_ms']), x['snd_cwnd'], round(x['rtt_us'] / 1000, 1))
"
```

## 自分で作ろう　`A01-NET-002-H2`

**作るファイル：** `03-net/02-tcp/tcpmodel.py`

<!-- design:03-net/02-tcp/tcpmodel.py -->
| 作るもの | すること |
|---|---|
| `bdp(bw_bps, rtt_s)` | 帯域（ビット毎秒）× 往復の時間（秒）を、バイトで返す |
| `rounds(size, init_cwnd=10, mss=1448, cap=None)` | size バイトを送り終えるのに必要な往復の回数。1往復目は `init_cwnd × mss`、そのあと往復ごとに2倍。`cap` があれば、1往復は `cap` まで。0以下の `init_cwnd`・`mss`・`cap` は `ValueError` |
| `transfer_time(size, rtt_s, bw_bps, rwnd=None, init_cwnd=10, mss=1448)` | 新しく接続して受け取るまでの見積もり：`rtt × (1 + rounds)`。`cap` は BDP と `rwnd` の小さいほう |
| `window_limited_bps(rwnd, rtt_s)` | 受信ウィンドウで抑えられたときの、速さの上限（ビット毎秒） |
<!-- /design -->

```bash
python check.py A01-NET-002-H2
```

## 測ってみよう

コンテナの中で、`tools/netem.sh` を使って、下りに遅延・帯域・損失を入れて測りました。

### 小さなデータは、往復の回数で決まる

![往復10、50、100、200ミリ秒で、100KB、1MB、10MBを受け取った時間の棒グラフと、H2の見積もり。見積もりは実測とよく合っている](img/tcp-sizes.svg)
<p class="fig-caption">H2 の見積もり（黒い線）は、実測とほぼ同じ。</p>

- 100KB は、往復10ミリ秒で0.046秒、200ミリ秒で0.81秒でした（約18倍）。帯域は同じ100Mbps です。握手1往復とデータ3往復の、合わせて4往復で決まっています
- 10MB でも、往復200ミリ秒では2.5秒かかりました。帯域だけで計算した0.8秒の3倍です

### cwnd を観察する

![20MBを往復100ミリ秒・100Mbpsで送ったときの、cwndとRTTの変化のグラフ。renoはcwndがBDPを大きく超えてRTTが300ミリ秒までのび、cubicは途中でスロースタートを抜けた](img/tcp-cwnd.svg)
<p class="fig-caption">cwnd を BDP より大きくしても速くならず、待ち行列で RTT がのびるだけ。</p>

- どの方式も、最初の約0.7秒は、cwnd が往復ごとにほぼ倍のペースで増えました（スロースタート）
- reno（損失なし）は、cwnd が約10MB まで増え、RTT が100ミリ秒から約300ミリ秒にのびました。BDP（1.25MB）を超えた分は、回線の手前の待ち行列にたまります
- cubic（損失なし）は、損失がないのに、RTT が増え始めたところで ssthresh が付き、スロースタートを抜けました
- cubic（損失0.2%）は、送り直し17回のたびに cwnd を減らしました

### 受信バッファと損失

![受信バッファを64KBに固定すると遠いほど遅くなるグラフと、損失が0.5パーセントを超えると速さが大きく落ちるグラフ](img/tcp-limits.svg)
<p class="fig-caption">受信バッファの固定と、わずかな損失が、遠い回線の速さを大きく下げる。</p>

- `SO_RCVBUF` を64KB に固定すると、往復100ミリ秒で7.0Mbps、200ミリ秒で3.5Mbps でした。OS にまかせると、28Mbps と16Mbps でした（4MB なので、スロースタートの時間も入っています）
- 往復50ミリ秒で、損失0.1%までは約50Mbps、0.5%で cubic 9.1Mbps・reno 5.4Mbps、1%では約4Mbps でした

### 閉じた接続は、しばらく残る

300回、新しい接続を作って閉じたあと、`ss -tan state time-wait` で数えると、TIME_WAIT の接続が約350ありました。RFC 9293 の状態の図では、TIME_WAIT は「2MSL」の時間が過ぎると消えます。短い接続をたくさん作ると、この数が増えていきます。

```mermaid
flowchart LR
  A["遠いと遅い"] --> B{"1回のデータが<br>小さい？"}
  B -->|"はい"| C["往復の回数を減らす<br>接続の使い回し<br>同時に取る・まとめる"]
  B -->|"大きい"| D{"ウィンドウが<br>BDP より小さい？"}
  D -->|"はい"| E["受信バッファの固定を外す<br>（TCP_INFO の rwnd_limited）"]
  D -->|"いいえ"| F{"損失がある？"}
  F -->|"はい"| G["回線を調べる<br>輻輳制御を見直す"]
  F -->|"いいえ"| H["本当に帯域が足りない"]
```

!!! question "考えてみよう　`A01-NET-002-Q2`"

    - ある記事に「速くするには、`SO_RCVBUF` と `SO_SNDBUF` を大きくすればよい」と書いてありました。いつでも正しいでしょうか。cwnd の観察の結果も使って考えてください。
    - 店のアプリが、注文のたびに新しく接続しています。1日に10万回の注文があると、何が起きる可能性がありますか。

!!! info "現場では"

    遠い拠点やスマートフォンの回線では、帯域より、往復の時間と損失が効くことがよくあります。まず「1回のデータの大きさ」と「往復の回数」を見積もり、回線を太くする前に、往復を減らす工夫（接続の使い回し・まとめて送る・近くに置く CDN）を考えます。
    受信バッファの大きさは、ふつうは OS にまかせます。古い記事やブログの設定を、測らずにまねると、この実験のように、遠い回線で大きく遅くなることがあります。
    待ち行列で遅延がのびる現象は「バッファブロート」と呼ばれます。損失ではなく、遅延の増え方を見て送る量を決める方式（BBR など）もあります。

## AIの仕事を確かめよう

「TCP を速くする設定」をAIに聞くと、`sysctl` の値の一覧がよく出てきます。効くかどうかは、見積もりと測定で確かめます。

```text
往復150ミリ秒の拠点で、10MB の画像50枚の取得が遅いです。Linux の TCP の設定で速くする方法を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 原因の見立て | 1枚ごとの接続と、往復の回数に触れているか。設定の一覧だけになっていないか |
| BDP の計算 | 帯域 × 往復の時間を、正しい単位で計算しているか（ビットとバイト） |
| バッファの設定 | 「大きく固定する」を勧めていないか。固定したら、`TCP_INFO` の `rwnd_limited_us` で確かめる |
| 効果 | 勧められた変更の前後で、`tools/netem.sh` の同じ条件で時間を測る |

## レビューしよう　`A01-NET-002-R1`

山田さんの報告：「遠い店の回線が細いので、50Mbps から200Mbps に変えましょう。受信バッファは、ブログで見た64KB にしてあります」

```bash
python3 tools/image_server.py 8000 &
sh tools/netem.sh 10 50mbit 0  && python3 review/sync_images.py 50      # 近い店
sh tools/netem.sh 150 50mbit 0 && python3 review/sync_images.py 50      # 遠い店
sh tools/netem.sh 150 200mbit 0 && python3 review/sync_images.py 50     # 遠い店・回線を太く
```

- 回線を200Mbps にすると、速くなりましたか。H2 の見積もりを使って、理由を説明してください。
- 遠い店でも速くなるように直してください。どれだけ速くなりましたか。回線の契約は変えるべきですか。

## Claudeと答え合わせしよう

```text
A01-NET-002-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - 速さの上限は「ウィンドウ ÷ 往復の時間」。回線を満たすには、BDP（帯域 × 往復の時間）分のウィンドウが要る
    - 小さなデータは、帯域ではなく往復の回数で決まる。遠い回線では、接続の使い回しや同時の取得で往復を減らす
    - 受信バッファを小さく固定すると、遠いほど遅い。わずかな損失でも、速さは大きく落ちる
    - `TCP_INFO` で、cwnd・RTT・何に止められていたか（rwnd_limited）を、送りながら観察できる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `AttributeError: module 'socket' has no attribute 'TCP_INFO'` | macOS で `get` を呼んでいないか。`get` はコンテナ（Linux）の中で使う |
| `bytes_acked` の値がおかしい | u64 は8バイト。位置120から `"<Q"` で読んでいるか |
| `rounds` が1つずれる | 「送った合計が size 以上になったら終わり」を、`>=` で比べているか |
| 測るたびに時間が大きく違う | 損失を入れると、確率で結果が変わる。何回か測って、最小や真ん中を見る |
| 終わったあとも通信が遅い | `sh tools/netem.sh off` で消したか |
| `bulk.py serve` の記録が空 | `tcpinfo.py` が同じフォルダにあるか。記録は、相手が受け取り終えてから書かれる |

!!! next "次のレベル"

    次のレッスンでは、通信を暗号にする TLS の「握手」を読みます。握手にも往復があり、遠い店ほど時間がかかります。店の端末を確かめる、クライアント証明書も扱います。
