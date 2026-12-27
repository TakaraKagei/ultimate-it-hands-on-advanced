---
id: A01-NET-006
title: DNSを深く知る（引っ越しの日に古い店へ行く）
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
  dig: "9.20"
sources:
  - title: "RFC 1035：Domain Names - Implementation and Specification"
    url: "https://www.rfc-editor.org/rfc/rfc1035"
  - title: "RFC 2308：Negative Caching of DNS Queries"
    url: "https://www.rfc-editor.org/rfc/rfc2308"
  - title: "RFC 4035：Protocol Modifications for the DNS Security Extensions"
    url: "https://www.rfc-editor.org/rfc/rfc4035"
  - title: "RFC 7208：Sender Policy Framework (SPF)"
    url: "https://www.rfc-editor.org/rfc/rfc7208"
  - title: "RFC 6376：DomainKeys Identified Mail (DKIM) Signatures"
    url: "https://www.rfc-editor.org/rfc/rfc6376"
  - title: "RFC 7489：DMARC（RFC 9989〜9991 で置きかえられた）"
    url: "https://www.rfc-editor.org/rfc/rfc7489"
---

# DNSを深く知る（引っ越しの日に古い店へ行く）

## このページでできるようになること

- DNS のメッセージをバイトから読み書きし、`dig` の表示の中身を説明できる
- TTL とキャッシュのしくみを測り、サーバーの引っ越しで古い答えがどれだけ残るかを見積もれる
- DNSSEC で答えが書きかえられていないことを確かめるしくみを、`dig` の結果で説明できる
- SPF・DKIM・DMARC で、メールの送り主をどう確かめるかを判定できる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `03-net/06-dns/zone.json` | 最初からある。練習用の `shop.test` の中身 |
| `03-net/06-dns/tools/auth_server.py` | 最初からある。練習用の権威 DNS（あなたの `dnsmsg.py` を使う） |
| `03-net/06-dns/tools/resolver.py` | 最初からある。答えを TTL のあいだ覚える、キャッシュ DNS |
| `03-net/06-dns/tools/watch.py` | 最初からある。名前を引き続け、答えが変わった時刻を記録する |
| `03-net/06-dns/tools/set_record.py` | 最初からある。`zone.json` のレコードを書きかえる |
| `03-net/06-dns/review/` | 最初からある（`A01-NET-006-R1`で調べる） |
| `03-net/06-dns/dnsmsg.py` | 自分で作る（`A01-NET-006-H1`） |
| `03-net/06-dns/mailauth.py` | 自分で作る（`A01-NET-006-H2`） |

## 案件の場面

!!! case "相談　メニューのサーバーの引っ越し"

    **北村CTOより：**
    メニューのサーバーを、新しいサーバーに引っ越します。お知らせのメールも、新しいメール配信サービスから送ります。山田さんが計画を立てたので、見てください。

    **山田さんより：**
    DNS を書きかえれば数分で広がるので、10分後に古いサーバーを止めます。メールは、なりすましを防ぐために DMARC を `p=reject` に強めます。

## まずイメージをつかもう

!!! analogy "例えると"

    お客さまは、お店の住所をメモに書いて持っています。メモには「この住所は1日のあいだ使ってよい」と書いてあります（TTL）。

    - お店が引っ越しても、メモを持っているお客さまは、メモの期限が切れるまで古い住所に行く
    - メモを書いた時刻は、お客さまごとにばらばら。だから、古い住所に行く人は少しずつ減っていく
    - 引っ越しの前に、メモの期限を短くしておけば、すぐに新しい住所が広まる

    **例えが合わないところ：** DNS の「メモ」を持っているのは、お客さま本人より、途中のキャッシュ DNS（プロバイダや会社の DNS）です。1つのキャッシュが、たくさんのお客さまに同じ答えを返します。

![左に、窓のシャッターが閉まった古い店と、引っ越しのトラックがある。右には新しい店がある。6人の客は手元のメモを見ながら古い店の前を歩き、1人だけが新しい店へ向かっている](img/dns.webp)
<p class="fig-caption">メモの住所は、期限が切れるまで変わらない。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| ドメイン名 | `www.example.com` のように、右ほど広い範囲を表す |
| 名前から IP アドレスへ | 名前から IP アドレスを引く仕組み。表は世界中に分かれている |
| キャッシュ | 一度引いた答えを、しばらく覚えておく。期限を過ぎたら、もう一度引く |
| UDP の 53 番 | DNS のふつうの問い合わせは、UDP の 53 番ポートで送る |
| メールの仕組み | 送るのは SMTP。送り主の名前は、だれでも書けてしまう |

### 名前を引く流れ

![アプリからキャッシュDNSに問い合わせ、キャッシュDNSが権威DNSに聞く流れ。答えはTTLのあいだ覚えられ、書きかえても古い答えが残ることを示す図](img/dns-flow.svg)
<p class="fig-caption">答えは、通り道のキャッシュに TTL のあいだ残る。</p>

### メッセージの形

DNS のメッセージは、12バイトのヘッダーと、4つの部分（質問・答え・権威・追加）でできています。

| 部分 | 中身 |
|---|---|
| ヘッダー（12バイト） | ID（問い合わせと答えを対にする番号）、フラグ、4つの部分の数 |
| フラグ | QR（0＝問い合わせ、1＝答え）、AA（権威 DNS の答え）、TC（切り詰めた）、RD（代わりに調べて）、RA（調べられる）、AD（DNSSEC で確かめた）、RCODE（0＝NOERROR、3＝NXDOMAIN など） |
| 名前 | ラベルごとに「長さ1バイト＋文字」。最後は0。ラベルは63バイトまで |
| 名前の圧縮 | 上の2ビットが `11` の2バイトは、メッセージの中の別の位置を指す（同じ名前を何度も書かない） |
| レコード | 名前・種類・クラス・TTL（4バイト、秒）・データの長さ・データ |

RFC 1035 では、TTL は、レコードをキャッシュしてよい時間（秒）です。UDP のメッセージは、もともと512バイトまでと決められています。

### ない名前も覚えられる

名前がないとき、権威 DNS は NXDOMAIN と一緒に SOA を返します。RFC 2308 では、この「ない」という答えは、SOA の MINIMUM と SOA の TTL の小さいほうのあいだキャッシュされます。

### DNSSEC

DNSSEC では、権威 DNS が答えに署名（RRSIG）を付けます。キャッシュ DNS は、親のゾーンから順に鍵（DNSKEY）と、その鍵の指紋（DS）をたどって、署名を確かめます。

```mermaid
flowchart LR
  R["ルート<br>（鍵は最初から知っている）"] -->|"DS（指紋）"| O[".org の鍵"]
  O -->|"DS（指紋）"| I["isc.org の鍵"]
  I -->|"RRSIG（署名）"| A["isc.org の A"]
```

RFC 4035 では、キャッシュ DNS は、答えのレコードを全部確かめられたときだけ、AD のフラグを立てます。確かめられないときに何が返るかは、このあと `dig` で見ます。

### メールの送り主を確かめる

| しくみ | 確かめること | DNS に置くもの |
|---|---|---|
| SPF | 送ってきた IP アドレスが、MAIL FROM（封筒の差出人）のドメインに許されているか | ドメインの TXT：`v=spf1 ip4:192.0.2.0/24 include:... -all` |
| DKIM | メールの署名が正しいか（途中で書きかえられていないか） | `セレクター._domainkey.ドメイン` の TXT：公開鍵 |
| DMARC | SPF か DKIM が pass し、しかもそのドメインが From（画面に出る差出人）とそろっているか。だめなときどうするか | `_dmarc.ドメイン` の TXT：`v=DMARC1; p=reject` |

- SPF の修飾子：`+`（pass、書かなければこれ）・`-`（fail）・`~`（softfail）・`?`（neutral）。DNS を引く仕組み（include など）が合わせて10回を超えたら permerror
- DMARC の「そろう」：relaxed（標準）なら組織のドメインが同じ、strict なら完全に同じ。`p` は none・quarantine・reject。`sp`（サブドメイン用）がなければ `p` と同じ

![Fromのドメインに対して、SPFとDKIMのどちらかがpassし、しかもドメインがそろっているとDMARCがpassになることを示す図](img/dns-mail.svg)
<p class="fig-caption">pass するだけでは足りない。From とそろっていること。</p>

!!! question "考えてみよう　`A01-NET-006-Q1`"

    `menu.shop.test` の TTL は 86400 秒（1日）です。12:00 に、権威 DNS の A レコードを新しいサーバーに書きかえます。

    - 古いサーバーに来るお客さまは、いつごろまで残ると思いますか。
    - TTL を先に短くしておくなら、いつ、何秒に下げますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>権威 DNS・キャッシュ DNS | 答えの持ち主 / 代わりに調べて、答えを覚えておく DNS |
| <span class="term-star">★</span>TTL | 答えをキャッシュしてよい時間（秒） |
| <span class="term-star">★</span>NXDOMAIN | その名前はない、という答え。これもキャッシュされる |
| <span class="term-star">★</span>DNSSEC | 答えに署名を付け、途中で書きかえられていないかを確かめるしくみ |
| <span class="term-star">★</span>SPF・DKIM・DMARC | 送ってきた IP / メールの署名 / From とそろっているかと、だめなときの扱い |
| ☆組織のドメイン | `mail.shop.example` の `shop.example` のような、登録された単位のドメイン |

## 自分で作ろう　`A01-NET-006-H1`

**作るファイル：** `03-net/06-dns/dnsmsg.py`（作業フォルダ`1-workspace`の中）

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 03-net/06-dns/dnsmsg.py
```

<!-- design:03-net/06-dns/dnsmsg.py -->
| 作るもの | すること |
|---|---|
| `TYPES` | `{"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "MX": 15, "TXT": 16, "AAAA": 28}` |
| `encode_name(name)` | `"shop.test"` → `b"\x04shop\x04test\x00"`。最後の `.` は無視。64バイト以上のラベルは `ValueError` |
| `read_name(msg, pos)` | `pos` から名前を読み、`(名前, 次の位置)` を返す。上の2ビットが `11` なら、残りの14ビットが指す位置へ飛ぶ（次の位置は、その2バイトの直後）。同じ位置へ2回飛んだら `ValueError` |
| `build_query(name, qtype="A", qid=0x1234, rd=True)` | 問い合わせのバイト列。フラグは RD だけ（`rd=False` なら0）。質問は1つ、クラスは1（IN） |
| `parse(msg)` | 辞書：`id`、`qr`・`aa`・`tc`・`rd`・`ra`・`ad`（真偽）、`rcode`（`"NOERROR"`・`"NXDOMAIN"` など）、`questions`（`(名前, 種類)` のリスト）、`answers`・`authority`・`additional`（`{"name", "type", "ttl", "data"}` のリスト） |
| レコードの `data` | A・AAAA：アドレスの文字列。NS・CNAME：名前。MX：`(優先度, 名前)`。TXT：文字列のリスト。SOA：`mname`・`rname`・`serial`・`refresh`・`retry`・`expire`・`minimum` の辞書 |
| `build_response(query, answers=(), rcode=0, authority=(), aa=True)` | 問い合わせへの答え。ID と質問は問い合わせのまま、QR と（`aa` なら）AA を立て、RD は問い合わせから写す。`answers`・`authority` は `(名前, 種類, TTL, データ)`。TXT の文字列は255バイトずつに分ける |
<!-- /design -->

```bash
python check.py A01-NET-006-H1
```

チェックでは、インターネットの DNS から実際に受け取った答え（`gmail.com` の MX、`_dmarc.google.com` の TXT）を読みます。圧縮された名前が出てきます。

できたら、コンテナの中で、あなたの `dnsmsg.py` を使う DNS サーバーを動かし、`dig` で引きます。

```bash
docker run --rm -it -v "$PWD:/work" uitho-lab     # 1-workspace で
cd /work/03-net/06-dns
python3 tools/auth_server.py 5300 zone.json &
python3 tools/resolver.py 5301 5300 &
dig @127.0.0.1 -p 5301 www.shop.test
dig @127.0.0.1 -p 5301 nothing.shop.test
```

`www.shop.test` は CNAME で `menu.shop.test` を指し、続けて A が返ります。2回目に引くと、TTL が減っています（キャッシュから返している）。

## 自分で作ろう　`A01-NET-006-H2`

**作るファイル：** `03-net/06-dns/mailauth.py`

<!-- design:03-net/06-dns/mailauth.py -->
| 作るもの | すること |
|---|---|
| `org_domain(domain)` | 組織のドメイン。ふつうは最後の2つのラベル。最後の2つが `co.jp`・`ne.jp`・`or.jp`・`ac.jp`・`go.jp`・`co.uk`・`com.au` のどれかなら、最後の3つ。小文字にし、最後の `.` は無視 |
| `spf_eval(domain, ip, lookup)` | `lookup(domain)` が返す SPF レコード（なければ `None`）で判定。`v=spf1` で始まらなければ `"none"`。左から順に `ip4:`・`ip6:`・`include:`・`all` を見て、最初に当たったものの修飾子の結果を返す。`include` は、行き先が `"pass"` のときだけ当たり。`include` が合わせて10回を超えたら `"permerror"`。どれにも当たらなければ `"neutral"` |
| `parse_dmarc(txt)` | `;` で区切ったタグを辞書に：`p`・`sp`（なければ `p`）・`adkim`・`aspf`（なければ `"r"`）・`pct`（なければ100）・`rua`（なければ `None`）。最初が `v=DMARC1`、2番目が `p` でなければ `ValueError`。`p`・`sp` が none・quarantine・reject 以外、`pct` が0〜100の外も `ValueError` |
| `dmarc_eval(from_domain, spf, dkim, record)` | `spf` は `(結果, MAIL FROM のドメイン)`、`dkim` は `[(結果, d= のドメイン), ...]`。そろっているかは、`"r"` なら組織のドメインが同じ、`"s"` なら完全に同じ。返すもの：`result`（`"pass"`・`"fail"`）、`spf_aligned`、`dkim_aligned`、`policy`（From が組織のドメインそのものなら `p`、サブドメインなら `sp`）、`action`（pass なら `"none"`、fail なら `policy`） |
<!-- /design -->

```bash
python check.py A01-NET-006-H2
```

## 測ってみよう

コンテナの中で、練習用の権威 DNS と、5つのキャッシュ DNS を動かしました。キャッシュごとに、名前を引き始める時刻をずらし（TTL の5分の1ずつ）、途中で権威 DNS の A レコードを書きかえました。

```bash
python3 tools/watch.py 5301 menu.shop.test 90 &
python3 tools/set_record.py zone.json menu.shop.test A 10.0.0.9
```

![書きかえてから古い答えが返り続けた秒の図。TTL 5なら最大4秒、30なら最大28秒、60なら最大59秒。最短120秒のキャッシュは114秒。先にTTLを下げると1.5秒。ない名前を足したときは27秒](img/dns-ttl.svg)
<p class="fig-caption">古い答えは「最大で TTL」残る。</p>

| TTL | 5つのキャッシュで、古い答えが残った秒 |
|---|---|
| 5秒 | 0.0・1.0・2.0・3.0・4.0 |
| 30秒 | 4.2・10.2・16.2・22.2・28.4 |
| 60秒 | 10.4・22.5・34.1・46.2・58.7 |

![TTL 60秒で、5つのキャッシュの答えが古い10.0.0.5から新しい10.0.0.9に変わる時刻を、横の帯で示した図。切り替わる時刻は、書きかえてから10〜59秒のあいだでばらばら](img/dns-timeline.svg)
<p class="fig-caption">書きかえた瞬間に切り替わるのではなく、キャッシュごとに順に切り替わる。</p>

- 古い答えは、そのキャッシュが答えを覚えた時刻しだいで、0秒から TTL まで残りました。「広がる」のではなく、キャッシュの期限が切れるのを待っています
- TTL を5秒にしても、120秒より短くは覚えない設定のキャッシュでは、114秒、古い答えが返りました。キャッシュがいつも TTL を守るとは限りません
- 先に TTL を60秒から5秒に下げ、60秒以上待ってから書きかえると、古い答えは1.5秒で消えました
- ない名前を一度引いたあとで、その名前を足しました。新しい答えが見えたのは27秒後でした（SOA の MINIMUM が30秒）

### インターネットの DNS で、DNSSEC とメールを見る

```bash
dig +dnssec isc.org A @1.1.1.1
dig dnssec-failed.org A @1.1.1.1
dig +cd dnssec-failed.org A @1.1.1.1
dig +short TXT _dmarc.google.com @1.1.1.1
```

| 問い合わせ | 結果 |
|---|---|
| `isc.org`（署名あり） | NOERROR。フラグに `ad`、答えに A と RRSIG |
| `dnssec-failed.org`（わざと署名を壊したテスト用の名前） | SERVFAIL。答えはない |
| 同じ名前に `+cd`（確かめなくてよい） | NOERROR。A が返る |
| `_dmarc.google.com` の TXT | `v=DMARC1; p=reject; rua=mailto:...` |
| `google.com` の TXT（SPF の行） | `v=spf1 include:_spf.google.com ~all` |

署名を確かめられないとき、キャッシュ DNS は「答えはない」と返します。書きかえられたかもしれない答えを返すより、返さないほうを選んでいます。

!!! question "考えてみよう　`A01-NET-006-Q2`"

    - 新しいキャンペーンのページ `campaign.shop.test` を、公開前に何人かが引いてしまいました（まだ名前がない）。公開したあと、その人たちにページが見えるまで、どれくらいかかりますか。何で決まりますか。
    - DMARC を、いきなり `p=reject` にせず、`p=none` から始めることが勧められるのはなぜですか。

!!! info "現場では"

    引っ越しの前に TTL を下げ、古い TTL のぶん待ってから書きかえます。書きかえたあとも、古いサーバーは古い TTL より長く動かし、アクセスのログが止まるのを見てから止めます。キャッシュの中には TTL を守らないものもあるからです。
    メールでは、配信サービスに、自分のドメインで MAIL FROM と DKIM の署名を付けてもらいます。DMARC は `p=none` で報告（rua）を集め、正しいメールが全部 pass するのを確かめてから、quarantine、reject と強めます。

## AIの仕事を確かめよう

```text
サーバーを引っ越します。DNS のレコードを書きかえたら、どれくらいで切り替わりますか。
```

| 確かめること | どう確かめるか |
|---|---|
| 「広がる」と説明していないか | 切り替わりは、キャッシュの期限切れで決まる。最大で古い TTL かかる、と説明しているか |
| 前もって TTL を下げる話があるか | 下げてから、古い TTL のぶん待つ必要があることまで言っているか |
| 古いサーバーをいつ止めるか | ログを見て止める、キャッシュが TTL を守らない場合がある、に触れているか |
| 実際に | `tools/watch.py` で、言われた手順どおりに切り替えて、古い答えが残る時間を測る |

## レビューしよう　`A01-NET-006-R1`

山田さんの計画：`03-net/06-dns/review/plan.md`。新しいメール配信サービスのテストメールの情報：`review/new_mail.json`。

- メニューのサーバーの引っ越しで、お客さまに何が起きますか。12:05 の確認で、何がわかりますか。
- 新しいメールを、あなたの `mailauth.py` で判定してください（SPF・DKIM・DMARC）。今の `p=quarantine` のとき、計画どおり `p=reject` にしたとき、それぞれどうなりますか。
- 直した計画を書いてください。

## Claudeと答え合わせしよう

```text
A01-NET-006-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - DNS の答えは、キャッシュに TTL のあいだ残る。書きかえても、古い答えは最大で TTL 残る。引っ越しの前に TTL を下げ、古いサーバーはログを見てから止める
    - 「ない」という答えも、SOA の MINIMUM と TTL の小さいほうのあいだ残る
    - DNSSEC は署名で答えを確かめる。確かめられないと、キャッシュ DNS は SERVFAIL を返す
    - DMARC は、SPF か DKIM が pass し、しかも From とそろうこと。配信サービスを使うときは、自分のドメインでそろえる

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 圧縮された名前で、読む位置がずれる | 飛んだあとの位置ではなく、指し先の2バイトの直後を「次の位置」として返しているか |
| `dig` で `connection refused` や `timed out` | `-p 5300` のようにポートを付けているか。サーバーをコンテナの中で動かしているか |
| `dig` に `recursion requested but not available` と出る | 練習用の権威 DNS は、代わりに調べない（RA を立てない）。キャッシュ DNS（:5301）に聞くとよい |
| 書きかえたのに、ずっと古い答え | キャッシュ DNS が覚えている。TTL のぶん待つか、`resolver.py` を起動し直す |
| SPF の `include` 先の `~all` で、全体が softfail になる | `include` は、行き先が pass のときだけ当たり。それ以外は次へ進む |
| DMARC が、SPF も DKIM も pass なのに fail | そのドメインが From とそろっているかを見る |

!!! next "次のレベル"

    次のレッスン（任意）では、IPv6 と、インターネットの道をつなぐ BGP を、手元のまねで動かします。
