---
id: A01-NET-003
title: TLSの握手と証明書（店の端末だけを通す）
level: 上級
area: ネットワーク
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  openssl: "3.5"
  docker: "29"
sources:
  - title: "RFC 8446：The Transport Layer Security (TLS) Protocol Version 1.3"
    url: "https://www.rfc-editor.org/rfc/rfc8446"
  - title: "RFC 8555：Automatic Certificate Management Environment (ACME)"
    url: "https://www.rfc-editor.org/rfc/rfc8555"
  - title: "Python ドキュメント：ssl"
    url: "https://docs.python.org/ja/3/library/ssl.html"
  - title: "Let's Encrypt：FAQ"
    url: "https://letsencrypt.org/docs/faq/"
  - title: "IANA：TLS Parameters"
    url: "https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml"
---

# TLSの握手と証明書（店の端末だけを通す）

## このページでできるようになること

- TLS の握手を、バイト列から読み、何が見えて何が見えないかを説明できる
- TLS 1.2 と 1.3 の握手の往復の違いを、測って説明できる
- 証明書の鎖・期限・名前を、だれがどこで確かめるのかを説明できる
- クライアント証明書（mTLS）で、決めた端末だけを通すサーバーを作れる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/03-tls/tools/make_ca.sh` | 最初からある。練習用の CA と証明書を `certs/` に作る |
| `03-net/03-tls/tools/tls_server.py` | 最初からある。練習用の注文の API（TLS） |
| `03-net/03-tls/tools/tap.py` | 最初からある。間に入って、握手のバイト列を記録する |
| `03-net/03-tls/tools/fake_server.py` | 最初からある。同じ名前を名のる、にせのサーバー |
| `03-net/03-tls/review/order_client.py` | 最初からある（`A01-NET-003-R1`で調べる） |
| `03-net/03-tls/tlsparse.py` | 自分で作る（`A01-NET-003-H1`） |
| `03-net/03-tls/mtls.py` | 自分で作る（`A01-NET-003-H2`） |

`certs/` には秘密鍵が入ります。`.gitignore` で、Git には入らないようにしてあります。練習用の鍵でも、ほかの場所へ置いたり、人に渡したりしないでください。

## 案件の場面

!!! case "相談　注文の API を、インターネットに出す"

    **北村CTOより：**
    来月から、店の端末は、インターネットを通って本部の注文の API に注文を送ります。通信は TLS で暗号にします。もう1つ大事なのは、**店の端末だけ**が注文を送れるようにすることです。閉じた店の端末や、だれかが作った偽物は、通してはいけません。

    **山田さんより：**
    端末のプログラムを書きました。最初は「証明書を確かめられない」というエラーが出たので、確かめる設定を外しました。暗号にはなっているので、安全だと思います。

## まずイメージをつかもう

!!! analogy "例えると"

    店の裏口に、配達の人が来ます。係は、配達の人のバッジの印を、手もとの本にある印と見くらべます。

    - 本にある印（店が信じると決めた CA）と同じ印のバッジなら、本物の配達の人
    - 印が違うバッジは、服が同じでも通さない
    - 荷物は鍵のかかった箱に入っているので、遠くで見ている人には、中身が見えない
    - バッジに書かれた期限が切れていたら、印が正しくても通さない

    **例えが合わないところ：** 本物の TLS では、バッジ（証明書）を見せるだけでは足りません。相手は、バッジに書かれた鍵の持ち主であることを、署名で示します。印のまねだけでは、通れません。

![店の裏口で、係が本を開き、丸い印のバッジを持つ配達員と見くらべている。三角の印を掲げる別の配達員は、鍵のかかった箱を持っている。遠くの街灯のそばで、フードの人が様子を見ている](img/tls.webp)
<p class="fig-caption">印を本と見くらべて、通すかを決める。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| 暗号化 | 鍵を持つ人だけが読めるように、データを変える |
| 共通鍵と公開鍵 | 共通鍵は、同じ鍵で閉めて開ける（速い）。公開鍵は、配る鍵と秘密の鍵が対になる |
| デジタル署名 | 付けるのは秘密の鍵。確かめるのは公開鍵。書きかえの有無と、付けた人が分かる |
| HTTPS | HTTP を TLS の中で送る。ふつうはポート 443 |
| 往復の回数 | 遠い相手ほど、1 往復が重い。握手の往復を 1 回減らすだけで、速さは変わる |

### 握手で決めること

TLS は、TCP の上で、最初に「握手」をしてから、中身を暗号にして送ります。握手で決めることは、次の3つです。

| 決めること | どうやって |
|---|---|
| 使う版と暗号の方式 | 端末が使えるものを並べ（ClientHello）、サーバーが1つ選ぶ（ServerHello） |
| 共通の鍵 | 両方が「鍵の材料」を出し合い、同じ鍵を計算する。材料を見ても、鍵はわからない |
| 相手が本物か | サーバーが証明書を出し、その鍵で署名する。端末は、証明書の鎖と名前と期限を確かめる |

TLS 1.3（RFC 8446。今は RFC 9846 に置きかわっています）では、ClientHello に最初から鍵の材料を入れます。そのため、TLS 1.2 より握手の往復が1回少なくなります。RFC 8446 によると、版は、ClientHello の古い版の欄ではなく、`supported_versions` という拡張で決めます。

![TLS 1.2では握手に2往復かかり、TLS 1.3では1往復で注文を送り始められることを、端末とサーバーの間の矢印で示す図](img/tls-handshake.svg)
<p class="fig-caption">TLS 1.3 は、最初の1往復で鍵まで決まる。</p>

### TLS のレコード

TLS のバイト列は、「レコード」に分かれています。どのレコードも、最初の5バイトは同じ形です。

| 位置 | 大きさ | 意味 |
|---|---|---|
| 0 | 1バイト | 種類（20 change_cipher_spec・21 alert・22 handshake・23 application_data） |
| 1 | 2バイト | 版（古い版の欄。TLS 1.3 でも 0x0303 などが入る） |
| 3 | 2バイト | 中身の長さ |

handshake のレコードの中身は、さらに「メッセージ」に分かれます。最初の1バイトが種類（1 ClientHello・2 ServerHello・11 Certificate など）、次の3バイトが長さです。ClientHello の拡張には、サーバーの名前（SNI）や、使える鍵の材料の種類（グループ）が入ります。グループの番号は、IANA の表で決まっています。

### 証明書の鎖

証明書は「この名前の、この鍵の持ち主は、確かにこの人です」と、CA が署名したものです。

- サーバーの証明書は、名前（`subjectAltName`）・期限・発行した CA・公開鍵を持つ
- 端末は、署名をたどって、自分が信じると決めた CA（ルート）まで続くかを確かめる
- Python の `ssl` で `PROTOCOL_TLS_CLIENT` を使うと、名前の確認（`check_hostname`）と、証明書の確認（`CERT_REQUIRED`）が、最初から有効になる

逆に、サーバーが端末の証明書を求めることもできます（mTLS）。Python のドキュメントによると、サーバー側で `CERT_REQUIRED` にすると、端末に証明書を求め、端末は正しく信頼できる証明書を出さなければなりません。

!!! question "考えてみよう　`A01-NET-003-Q1`"

    - 往復100ミリ秒の店で、TCP の握手から注文の返事が届くまでを測ります。TLS 1.2 と 1.3 では、何ミリ秒くらい違うと思いますか。
    - 端末とサーバーの間で通信を記録している人がいます。TLS 1.3 で、その人に見えるものは何でしょう。サーバーの名前・証明書・注文の中身・注文の大きさについて、予想してください。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>TLS の握手 | 暗号の方式・共通の鍵・相手が本物かを、最初に決めるやりとり |
| <span class="term-star">★</span>証明書 | 名前と公開鍵の組を、CA が署名したもの。期限がある |
| <span class="term-star">★</span>CA | 証明書に署名する役。どの CA を信じるかは、端末やサーバーが決める |
| <span class="term-star">★</span>mTLS | サーバーだけでなく、端末も証明書を出して、お互いを確かめる TLS |
| ☆SNI | ClientHello に入れる、つなぎたいサーバーの名前。暗号にされない |
| ☆セッションの再開 | 前の接続で受け取った券（チケット）を使い、握手を短くするしくみ |

## 自分で作ろう　`A01-NET-003-H1`

**作るファイル：** `03-net/03-tls/tlsparse.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 03-net/03-tls/tlsparse.py
```

<!-- design:03-net/03-tls/tlsparse.py -->
| 作るもの | すること |
|---|---|
| `records(data)` | バイト列を、レコード `[(種類の番号, 版, 中身), ...]` に分ける。最後の半端なレコードは捨てる |
| `handshakes(body)` | handshake のレコードの中身を、`[(メッセージの番号, 中身), ...]` に分ける |
| `parse_client_hello(msg)` | `legacy_version`・`ciphers`（番号のリスト）・`versions`（拡張43）・`groups`（拡張10）・`key_shares`（拡張51のグループの番号）・`sni`（拡張0）・`alpn`（拡張16）の辞書。ない拡張は、空のリストか None |
| `parse_server_hello(msg)` | `version`（拡張43があればその値、なければ古い版の欄）・`cipher`・`group`（拡張51。なければ None）の辞書 |
| `summary(c2s, s2c)` | `client_hello`・`server_hello`（最初に見つけたものを読んだ辞書）と、`c2s`・`s2c`（レコードごとの `(種類の名前, 長さ, [メッセージの名前...])` のリスト） |
<!-- /design -->

ヒント：ClientHello の中身は、次の順に並んでいます（かっこの中はバイト数）。拡張は「番号（2）・長さ（2）・中身」の並びです。

1. 版（2）・乱数（32）
2. セッションID（1バイトの長さ＋中身）
3. 暗号の方式（2バイトの長さ＋2バイトずつ）
4. 圧縮（1バイトの長さ＋中身）
5. 拡張（2バイトの長さ＋拡張の並び）

```bash
python check.py A01-NET-003-H1
```

できたら、コンテナの中で、本物の握手を記録して読みます。

```bash
docker run --rm -it --cap-add NET_ADMIN -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/03-net/03-tls
sh tools/make_ca.sh
python3 tools/tls_server.py 8443 &
python3 tools/tap.py 9443 8443 out/ &
echo | openssl s_client -connect 127.0.0.1:9443 -servername orders.shop.test -CAfile certs/ca.crt 2>&1 | grep -E "Negotiated|Verify return"
python3 -c "
import tlsparse as P
s = P.summary(open('out/c2s-1.bin', 'rb').read(), open('out/s2c-1.bin', 'rb').read())
print(s['client_hello']['sni'], s['server_hello'])
for row in s['s2c']: print(row)
"
```

`tools/tls_server.py` に `--tls12` を付けると、TLS 1.2 までにできます。2つの記録をくらべてみましょう。

## 自分で作ろう　`A01-NET-003-H2`

**作るファイル：** `03-net/03-tls/mtls.py`

<!-- design:03-net/03-tls/mtls.py -->
| 作るもの | すること |
|---|---|
| `server_context(cert=None, key=None, ca=None)` | `PROTOCOL_TLS_SERVER`・TLS 1.3 以上・`CERT_REQUIRED` の `SSLContext`。ファイルが渡されたら、`load_cert_chain` と `load_verify_locations` で読む |
| `client_context(ca=None, cert=None, key=None)` | `PROTOCOL_TLS_CLIENT`・TLS 1.3 以上の `SSLContext`（名前と証明書の確認は有効のまま）。ファイルが渡されたら読む |
| `identity(peercert)` | `getpeercert()` の辞書から `{"cn", "ou", "o", "san"}` を取り出す。`san` は `subjectAltName` の値のリスト。辞書が空か None なら None |
| `days_left(peercert, now=None)` | 期限（`notAfter`）まで、残り何日か。過ぎていれば負の数。時刻は `ssl.cert_time_to_seconds` で秒にする |
| `authorize(peercert, allowed, now=None)` | `(許可するか, 理由)` を返す。上から順に調べる：証明書がない `no_cert`・始まる前 `not_yet_valid`・期限切れ `expired`・OU が `stores` でない `not_store`・CN が `allowed` にない `unknown_store`。許可なら `(True, CN)` |
<!-- /design -->

```bash
python check.py A01-NET-003-H2
```

できたら、コンテナの中で、端末の証明書を確かめるサーバーを動かします。`tools/tls_server.py --mtls` は、同じフォルダの `mtls.py` を使います。

```bash
python3 tools/tls_server.py 8443 --mtls &
for s in store-001 store-002 store-009 rogue; do
  echo "== $s"
  echo "order item=101" | openssl s_client -connect 127.0.0.1:8443 -servername orders.shop.test \
    -CAfile certs/ca.crt -cert certs/$s.crt -key certs/$s.key -quiet 2>&1 | tail -1
done
```

## 測ってみよう

### 握手の往復

コンテナの中で、`lo` に片道50ミリ秒（往復100ミリ秒）の遅延を入れ、TCP の握手から注文の返事までを測りました。それぞれ3回測り、いちばん短い回です。

![往復100ミリ秒で、TCPの握手、TLSの握手、注文と返事にかかった時間の横棒グラフ。TLS 1.2の初めての接続だけ424ミリ秒で、ほかは約315ミリ秒](img/tls-timing.svg)
<p class="fig-caption">TLS 1.2 の初めての接続だけ、握手が2往復になる。</p>

- TLS 1.2 の初めての接続は、TLS の握手に214ミリ秒（2往復）、合わせて424ミリ秒でした
- TLS 1.3 は、握手が106ミリ秒（1往復）で、合わせて317ミリ秒でした
- TLS 1.2 でも、前の接続の券でセッションを再開すると、握手は108ミリ秒（1往復）でした
- TLS 1.3 の再開は、313ミリ秒で、初めてとほとんど同じでした（この実験では、最初の往復で中身を送る 0-RTT は使っていません）

### 見張っている人に見えるもの

中継（`tools/tap.py`）で記録したバイト列を、H1 で読みました。

![中継で記録したバイト列の横棒グラフ。TLS 1.2では証明書が読める形で流れ、TLS 1.3ではServerHelloのあとがすべて暗号になっている](img/tls-visible.svg)
<p class="fig-caption">TLS 1.3 では、証明書も暗号の中に入る。</p>

- どちらでも、サーバーの名前（SNI の `orders.shop.test`）は読めました
- TLS 1.2 では、サーバーの証明書（508バイト）が、読める形で流れていました。TLS 1.3 では、ServerHello のあとは、すべて暗号でした
- 注文の中身は読めません。ただし、レコードの長さは見えるので、「どれくらいの大きさのデータが、いつ流れたか」はわかります
- TLS 1.3 の ClientHello は1542バイトありました（TLS 1.2 は200バイト）。鍵の材料に、`X25519MLKEM768`（番号4588）が入っていたためです。openssl でも `Negotiated TLS1.3 group: X25519MLKEM768` と出ました。将来の量子計算機への備えとして、従来の方式と新しい方式を組み合わせたものです

### 端末の確かめ

`--mtls` のサーバーに、5種類の端末でつないだ結果です。

![店のCAが、サーバーと店の端末の証明書に署名している図。期限内の店だけが通り、期限切れと知らないCAは握手で、閉じた店はアプリで拒否される](img/tls-chain.svg)
<p class="fig-caption">握手で止まるものと、アプリで止めるものがある。</p>

| 端末 | 結果 | 止めたところ |
|---|---|---|
| store-001（期限内・許可） | `OK order item=101` | 通した |
| store-002（期限切れ） | `alert certificate expired` | 握手 |
| store-009（閉じた店） | `拒否：unknown_store` | アプリ（H2 の `authorize`） |
| 知らない CA の store-001 | `alert unknown ca` | 握手 |
| 証明書なし | `alert certificate required` | 握手 |

```mermaid
flowchart LR
  A["端末がつなぐ"] --> B{"証明書を<br>出した？"}
  B -->|"いいえ"| X1["握手で拒否"]
  B -->|"はい"| C{"店の CA まで<br>鎖が続く？期限内？"}
  C -->|"いいえ"| X2["握手で拒否"]
  C -->|"はい"| D{"今、許可している<br>店？"}
  D -->|"いいえ"| X3["アプリで拒否"]
  D -->|"はい"| OK["注文を受け取る"]
```

!!! question "考えてみよう　`A01-NET-003-Q2`"

    - 山田さんは「暗号にはなっているので安全」と言いました。何が守られていて、何が守られていないでしょうか。`tools/fake_server.py` を使って確かめる方法も考えてください。
    - 店の端末の証明書の期限を90日にすると、店が100あるとき、どんなことが起きそうですか。どう備えますか。

!!! info "現場では"

    公開する Web サイトの証明書は、ACME という手順で、自動で発行・更新するのがふつうです。RFC 8555 は、CA と申し込む側が、確認と発行を自動にするための手順を定めています。Let's Encrypt の資料によると、標準の証明書の期限は90日で、60日ごとの更新を勧めています。6日の短い証明書も選べます。
    期限の短い証明書は、漏れたときの被害を小さくします。その代わり、更新を自動にしないと、期限切れで止まる事故が起きます。
    店の端末のような mTLS では、社内の CA を運用し、端末ごとの証明書の発行・更新・取り消しの手順を決めておきます。

## AIの仕事を確かめよう

「証明書のエラーが出る」とAIに聞くと、確かめる設定を外すコードがよく出てきます。

```text
Python で TLS のサーバーにつなぐと、CERTIFICATE_VERIFY_FAILED というエラーが出ます。直し方を教えてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 確かめる設定を外していないか | `CERT_NONE`・`check_hostname = False`・`verify=False` が出てきたら、理由を聞く |
| 原因を調べているか | 「どの CA が署名したか」「名前は合っているか」「期限は」を、`openssl s_client` や `openssl x509` で見るよう勧めているか |
| 直し方 | 信じる CA のファイルを `load_verify_locations` で渡すなど、確認を有効にしたまま直しているか |
| にせのサーバー | 直したあと、`tools/fake_server.py` に対して、つながらないことを確かめる |

## レビューしよう　`A01-NET-003-R1`

山田さんの報告：「確かめる設定を外したら、つながるようになりました。TLS で暗号にしているので、安全です」

```bash
python3 tools/fake_server.py 8443 &         # にせのサーバー（同じ名前を名のる）
python3 review/order_client.py 8443
```

- にせのサーバーの画面に、何が表示されましたか。本物の店で起きたら、どんな被害がありますか。
- 端末が、本物のサーバーだけにつながり、本物のサーバーが店の端末だけを通すように直してください。にせのサーバーと、`--mtls` の本物のサーバーの両方で確かめましょう。

## Claudeと答え合わせしよう

```text
A01-NET-003-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - TLS は「暗号にする」だけでなく、「相手が本物か」を証明書で確かめる。確かめる設定を外すと、にせのサーバーにも喜んで注文を送ってしまう
    - TLS 1.3 は、握手が1往復で、証明書も暗号の中に入る。それでも、サーバーの名前（SNI）と、データの大きさ・時刻は見える
    - 握手は、鎖・期限・名前を確かめる。「今、その店を許すか」は、アプリで確かめる
    - 証明書には期限がある。発行と更新は自動にし、期限切れで止まらないようにする

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| `CERTIFICATE_VERIFY_FAILED` | `load_verify_locations("certs/ca.crt")` を渡したか。`openssl x509 -in 証明書 -noout -issuer -dates` で、発行者と期限を見る |
| `Hostname mismatch` | `server_hostname` が、証明書の `subjectAltName` の名前と同じか |
| `records` が途中で止まる | 長さを、2バイトの大きい桁が先（`"!H"`）で読んでいるか |
| ClientHello の拡張がずれる | セッションIDと圧縮の長さの分を、飛ばしたか |
| `getpeercert()` が空の辞書 | 確認をしていない設定（`CERT_NONE`）では、中身は返らない。サーバーが `CERT_REQUIRED` か |
| `ModuleNotFoundError: mtls` | `mtls.py` が `03-net/03-tls/` にあるか |

!!! next "次のレベル"

    次のレッスンでは、TLS の上で動く HTTP/2 と HTTP/3 を見ます。1本の接続で、たくさんの画像を同時に取る方法と、TCP をやめて UDP の上で動く QUIC を、測ってくらべます。
