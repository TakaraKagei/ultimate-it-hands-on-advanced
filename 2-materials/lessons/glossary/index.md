# 用語辞典

上級編の各レッスンの「覚えておく言葉」をまとめたページです。詳しい説明は、「学ぶページ」のレッスンで確認しましょう。

- <span class="term-star">★</span> 説明できる：自分の言葉で説明できるようにする用語
- ☆ 聞いたことがある：名前と大まかな位置づけが分かればよい用語

このページは `tools/build_glossary.py` で自動で作っています。直接編集せず、各レッスンの表を直してください。

## 00 上級の始め方

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>Dev Container（開発用コンテナ） | 開発するための環境を、設定ファイルでコンテナとして決める仕組み | [上級の道具をそろえる](../advanced/00-start/02-tools.md) |
| <span class="term-star">★</span>再現性（さいげんせい） | だれが・いつ・どこでやっても、同じ結果になること | [上級の道具をそろえる](../advanced/00-start/02-tools.md) |
| ☆docker-outside-of-docker | コンテナの中から、外（パソコン）のDockerを使う方法 | [上級の道具をそろえる](../advanced/00-start/02-tools.md) |
| <span class="term-star">★</span>分布（ぶんぷ） | 何度も測った値が、どのあたりに何回出たかの広がり | [測ってから考える](../advanced/00-start/03-measure.md) |
| <span class="term-star">★</span>中央値（median、p50） | 小さい順に並べて、真ん中の値 | [測ってから考える](../advanced/00-start/03-measure.md) |
| <span class="term-star">★</span>パーセンタイル（p95・p99） | 小さい順に並べて、その割合の位置にある値 | [測ってから考える](../advanced/00-start/03-measure.md) |
| <span class="term-star">★</span>ウォームアップ | 測る前に何回か空回しして、温まる前の遅い回を捨てること | [測ってから考える](../advanced/00-start/03-measure.md) |
| ☆外れ値（はずれち） | ほかとかけ離れた値。雑音で出ることが多い | [測ってから考える](../advanced/00-start/03-measure.md) |
| ☆ブートストラップ | 手元の結果から選び直しをくり返し、結果のばらつきを見積もる方法 | [測ってから考える](../advanced/00-start/03-measure.md) |
| ☆信頼区間（しんらいくかん） | 測り直したら値がこのくらいの範囲に入りそう、という区間（このページでは95%の区間） | [測ってから考える](../advanced/00-start/03-measure.md) |

## 01 コンピュータ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>パイプライン | 命令の処理を段に分け、前の命令が終わる前に次の命令を始めて、重ねて進める仕組み | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| <span class="term-star">★</span>分岐予測 | 分岐の結果が出る前に、過去の記録から結果を予想して、先の命令を進める仕組み | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| <span class="term-star">★</span>分岐予測ミス | 予想が外れて、進めた命令を捨ててやり直すこと。その分の時間を損する | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| <span class="term-star">★</span>最適化の段階 | コンパイラにどこまで書き換えを許すかの指定（`-O0`・`-O1`・`-O2` など） | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| ☆ベクトル化（SIMD） | 1つの命令で、複数の値をまとめて計算する形に書き換えること | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| ☆依存の鎖 | 前の計算の答えを次の計算が使う並び。鎖の長さだけ、待ちが積み重なる | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| ☆アセンブリ | CPUの命令を、人が読める文字で書いたもの。コンパイラの出力を確かめるのに使う | [CPUの中で起きていること（分岐予測とパイプライン）](../advanced/01-comp/01-cpu.md) |
| <span class="term-star">★</span>キャッシュ | CPUとメモリの間にある、小さくて速い記憶。最近使ったデータを置いておく | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| <span class="term-star">★</span>キャッシュライン | キャッシュがメモリとやりとりする単位。この教材のMacでは128バイト | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| <span class="term-star">★</span>ヒット・ミス | 読みたいデータがキャッシュにあること・ないこと | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| <span class="term-star">★</span>セット・アソシアティブ | 住所の一部で入るセットを決め、各セットに決まった数（ways）まで入れるキャッシュの作り方 | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| ☆LRU | いちばん長く使っていないものから追い出す決め方 | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| ☆レイテンシ | 頼んでから届くまでの時間。ここでは、メモリを1回読むのにかかる時間 | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| ☆ポインタをたどる測り方 | 次に読む住所を、読んだ値で決める測り方。読みを重ねられないので、1回の時間が分かる | [メモリの階層を測る](../advanced/01-comp/02-memory.md) |
| <span class="term-star">★</span>並行と並列 | 並行は、待ちを重ねて全体を早く終えること。並列は、いくつもの CPU で同時に計算すること | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| <span class="term-star">★</span>GIL | CPython で、一度に 1 つのスレッドしか Python のコードを動かせないようにする鍵 | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| <span class="term-star">★</span>競合状態とロック | 同時に書いて結果がこわれること。ロックで、一度に 1 つだけが触るようにする | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| ☆デッドロック | 2 つが、お互いの鍵を待って止まること。鍵をとる順をそろえて防ぐ | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| ☆アムダールの法則 | 並列にできない部分が、速さの上限を決める。倍率 ＝ 1 ÷ ((1 − p) ＋ p ÷ n) | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| ☆セマフォ | 同時に使える数を数える仕組み。同時に動かす数の上限に使う | [並行と並列（スレッド・プロセス・asyncio・GIL）](../advanced/01-comp/03-concurrency.md) |
| <span class="term-star">★</span>エンディアン | 2バイト以上の数を、大きい桁と小さい桁のどちらから並べるかの決まり | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| <span class="term-star">★</span>2の補数 | 負の数の表し方。1バイトなら `ff` が −1、`80` が −128 | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| <span class="term-star">★</span>ビット演算 | ビットをずらす（`>>`・`<<`）、残す（`&`）、立てる（OR）、反転する（`^`）計算 | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| <span class="term-star">★</span>CRC | データから計算する確かめの数。途中で壊れたことに気づくために使う | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| ☆フレーム | 通信やログで、1つのまとまりとして送るバイト列 | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| ☆パディング | 数の位置をそろえるために入る、意味のないすき間のバイト | [バイナリとビット（レジの通信の形式を読む）](../advanced/01-comp/04-binary.md) |
| <span class="term-star">★</span>浮動小数点数 | 符号・指数部・仮数部で、大きな数も小さな数も同じ割合の細かさで表す方法 | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| <span class="term-star">★</span>丸め誤差 | 計算の結果を、表せるいちばん近い値に寄せたときのずれ | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| <span class="term-star">★</span>桁落ち | ほとんど同じ大きさの数を引いて、正しい桁が消えてしまうこと | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| <span class="term-star">★</span>Decimal | 10進数のまま計算する Python の数。お金の計算に使う | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| ☆ulp | 隣の float との間隔 | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| ☆Kahan の総和 | 丸めで落ちた分を覚えておき、次の足し算で戻す総和の方法 | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| ☆偶数丸め | ちょうど半分のとき、偶数のほうへ寄せる丸め方。`round()` の丸め方 | [浮動小数点と丸め（ポイントの合計がずれる）](../advanced/01-comp/05-float.md) |
| <span class="term-star">★</span>コードポイント | Unicode で、1つの文字に付けた番号。`U+30AC` のように書く | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| <span class="term-star">★</span>UTF-8 | コードポイントを、1〜4バイトの並びにする決まり | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| <span class="term-star">★</span>正規化 | 同じ見た目・意味の文字列を、決まった1つの並べ方にそろえること | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| <span class="term-star">★</span>NFC・NFKC | NFC は並べ方だけをそろえる形。NFKC は互換の文字（半角カナ・全角英数字・丸数字など）までそろえる形 | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| ☆結合文字 | 前の文字にくっついて1つに見える文字。濁点（`U+3099`）など | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| ☆ゼロ幅スペース | 画面には何も出ない、見えない文字（`U+200B`） | [Unicodeの正規化（同じ名前の会員が2人いる）](../advanced/01-comp/06-unicode.md) |
| <span class="term-star">★</span>バイトコード | Python のソースを翻訳した、仮想マシン用の命令の並び。`dis` で見られる | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |
| <span class="term-star">★</span>仮想マシン（インタープリター） | バイトコードを1命令ずつ取り出し、見分けて、実行するプログラム | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |
| <span class="term-star">★</span>スタックマシン | 値を積み重ねた山（スタック）を使って計算するしくみ | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |
| <span class="term-star">★</span>構文木（AST） | ソースを、文や式の木の形にしたもの。`ast` で扱える | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |
| ☆特化 | 実行中に見た型に合わせて、速い版の命令に取りかえること | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |
| ☆定数のたたみこみ | 定数だけの式を、翻訳のときに計算しておくこと | [Pythonの中身（バイトコードと小さな仮想マシン）](../advanced/01-comp/07-pyvm.md) |

## 02 OSとLinux

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>システムコール | プログラムが OS（カーネル）に頼みごとをするときの入口 | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| <span class="term-star">★</span>カーネル | OS の中心。ファイル・メモリ・プロセス・ネットワークを管理する | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| <span class="term-star">★</span>ファイル記述子 | 開いたファイルを指す、小さな0以上の整数 | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| <span class="term-star">★</span>バッファ | 読み書きするデータを、まとめて渡すためにためておく場所 | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| ☆strace | プログラムが出したシステムコールを記録する道具 | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| ☆ユーザー空間 | ふつうのプログラムが動く場所。カーネルの外側 | [システムコールを観察する（ファイルを開くだけで遅い）](../advanced/02-os/01-syscall.md) |
| <span class="term-star">★</span>仮想メモリ | プロセスごとに用意された番地を、ページの単位で本物のメモリに結びつけるしくみ | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| <span class="term-star">★</span>ページ | 仮想メモリの単位。この実験室では4096バイト | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| <span class="term-star">★</span>ページフォールト | まだ本物の枠がないページにさわったとき、OS に知らせること | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| <span class="term-star">★</span>RSS | 本物のメモリに載っている量 | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| ☆OOM killer | メモリが足りなくなったとき、プロセスを止めて取り戻す OS のしくみ | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| ☆cgroup | プロセスの集まりに、メモリや CPU の上限を付ける Linux のしくみ | [仮想メモリとページ（メモリが足りずに落ちる）](../advanced/02-os/02-memory.md) |
| <span class="term-star">★</span>ページキャッシュ | OS が、ファイルの中身をメモリに置いておく場所。書いたデータも、まずここに入る | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| <span class="term-star">★</span>fsync | ファイルの中身を、ディスクまで書いてもらうシステムコール | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| <span class="term-star">★</span>atomic（不可分） | 途中の状態が外から見えないこと。「前」か「後」のどちらか | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| ☆Dirty | ページキャッシュにあって、まだディスクに書いていないデータ | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| ☆JSON Lines | 1行に1つの JSON を書く形式。足すだけで保存できる | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| ☆グループコミット | いくつかの記録をまとめて、1回の fsync で残すこと | [ファイルとI/O（停電で注文が消えないように）](../advanced/02-os/03-fileio.md) |
| <span class="term-star">★</span>ユニットとタイマー | systemd が扱う単位。タイマーが、決まった時刻にサービスを起こす | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| <span class="term-star">★</span>リソースの上限 | `MemoryMax=`・`CPUQuota=`・`TimeoutStartSec=`。cgroup で、使ってよい量を決める | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| <span class="term-star">★</span>サンドボックス | `ProtectSystem=`・`PrivateTmp=` など。触ってよい場所と権限を絞る | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| ☆`Persistent=` | 止まっていたあいだに逃した回を、起きたあと 1 回だけ取り戻す | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| ☆資格情報（credential） | 秘密を、環境変数ではなくファイルで、そのユニットにだけ渡す仕組み | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| ☆exposure level | `systemd-analyze security` が示す 0〜10 の数。高いほど、守りが少ない | [systemdを使いこなす（毎晩の集計を確実に動かす）](../advanced/02-os/04-systemd.md) |
| <span class="term-star">★</span>ACL と mask | 特定の利用者・グループに許可を足す仕組み。mask が、その上限になる | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| <span class="term-star">★</span>setgid と sticky | フォルダのグループを引きつがせる印。自分のファイルだけ消せるようにする印 | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| <span class="term-star">★</span>最小の権限 | 仕事に必要な分だけを渡すこと。sudo は役割ごとに、命令を決めて渡す | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| ☆既定の ACL | フォルダに付ける ACL。中に新しく作ったものに引きつがれる | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| ☆シェルへの脱出 | less・vi・find など、許された道具から別の命令を動かし、root の力を使うこと | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| ☆sudoedit | ファイルの編集だけを、root の力で安全に許す仕組み | [権限の細かい設計（共有フォルダの事故を防ぐ）](../advanced/02-os/05-perms.md) |
| <span class="term-star">★</span>NUL 区切り | ファイル名に入らない文字（NUL）で区切ること。`-print0` と `-0` | [シェルからPythonへ（JSONのログを大量に調べる）](../advanced/02-os/06-shell-python.md) |
| ☆百分位（nearest-rank） | 小さい順に並べた ceil(q/100 × n) 番目の値 | [シェルからPythonへ（JSONのログを大量に調べる）](../advanced/02-os/06-shell-python.md) |
| ☆シェルインジェクション | 引用されていない値が、シェルの命令として読まれてしまうこと | [シェルからPythonへ（JSONのログを大量に調べる）](../advanced/02-os/06-shell-python.md) |

## 03 ネットワーク

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>パケット | ネットワークで送る、小さく区切ったデータのかたまり | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| <span class="term-star">★</span>seq・ack | TCP の、バイトの番号と、「ここまで受け取った」の返事 | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| <span class="term-star">★</span>再送 | 届かなかったパケットを、もう一度送ること | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| <span class="term-star">★</span>RTO | 返事を待つ時間の上限。切れたら送り直す | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| ☆pcap | パケットの記録の、ファイルの形式 | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| ☆p99 | 遅いほうから1%の位置の値。「ときどき」の遅さを表す | [パケットを読む（ときどき遅い）](../advanced/03-net/01-packets.md) |
| <span class="term-star">★</span>BDP | 帯域 × 往復の時間。回線を満たすのに必要な、送ったまま待てる量 | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| <span class="term-star">★</span>ウィンドウ | 返事を待たずに送ってよい量。rwnd と cwnd の小さいほう | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| <span class="term-star">★</span>スロースタート | cwnd を、往復ごとにおよそ2倍にして、回線の太さを探るしくみ | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| <span class="term-star">★</span>輻輳制御 | 損失や遅延の増え方から、送る量を調べて減らすしくみ | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| ☆CUBIC | Linux などで標準の輻輳制御。三次関数で cwnd を増やす | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| ☆TIME_WAIT | 閉じたあと、しばらく接続の情報を残しておく状態 | [TCPの流量と輻輳（遠い店だけ遅い）](../advanced/03-net/02-tcp.md) |
| <span class="term-star">★</span>TLS の握手 | 暗号の方式・共通の鍵・相手が本物かを、最初に決めるやりとり | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| <span class="term-star">★</span>証明書 | 名前と公開鍵の組を、CA が署名したもの。期限がある | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| <span class="term-star">★</span>CA | 証明書に署名する役。どの CA を信じるかは、端末やサーバーが決める | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| <span class="term-star">★</span>mTLS | サーバーだけでなく、端末も証明書を出して、お互いを確かめる TLS | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| ☆SNI | ClientHello に入れる、つなぎたいサーバーの名前。暗号にされない | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| ☆セッションの再開 | 前の接続で受け取った券（チケット）を使い、握手を短くするしくみ | [TLSの握手と証明書（店の端末だけを通す）](../advanced/03-net/03-tls.md) |
| <span class="term-star">★</span>多重化 | 1本の接続で、たくさんのリクエストを同時に扱うこと | [HTTP/2とHTTP/3（アプリの読み込みが遅い）](../advanced/03-net/04-http2.md) |
| <span class="term-star">★</span>ストリーム | HTTP/2・HTTP/3 で、1つのリクエストと返事の組。番号で区別する | [HTTP/2とHTTP/3（アプリの読み込みが遅い）](../advanced/03-net/04-http2.md) |
| <span class="term-star">★</span>先頭の詰まり（HOL） | 前のデータがそろうまで、後ろのデータが届いていても渡せないこと | [HTTP/2とHTTP/3（アプリの読み込みが遅い）](../advanced/03-net/04-http2.md) |
| <span class="term-star">★</span>QUIC | UDP の上で、暗号・再送・ストリームを扱うプロトコル。HTTP/3 が使う | [HTTP/2とHTTP/3（アプリの読み込みが遅い）](../advanced/03-net/04-http2.md) |
| ☆HPACK | HTTP/2 のヘッダーを縮めるしくみ。静的表・動的表・ハフマン符号 | [HTTP/2とHTTP/3（アプリの読み込みが遅い）](../advanced/03-net/04-http2.md) |
| <span class="term-star">★</span>ロードバランサ | リクエストや接続を、複数の振り分け先に分けるしくみ | [ロードバランサを作る（1台では足りない）](../advanced/03-net/05-lb.md) |
| <span class="term-star">★</span>L4・L7 | 接続ごとに振り分けるか（L4）、HTTP のリクエストごとに振り分けるか（L7） | [ロードバランサを作る（1台では足りない）](../advanced/03-net/05-lb.md) |
| <span class="term-star">★</span>ヘルスチェック | 振り分け先が元気かを確かめて、壊れた台を外すしくみ | [ロードバランサを作る（1台では足りない）](../advanced/03-net/05-lb.md) |
| <span class="term-star">★</span>冪等 | 同じリクエストを何回やっても、結果が1回と同じになる性質 | [ロードバランサを作る（1台では足りない）](../advanced/03-net/05-lb.md) |
| ☆冪等キー | 注文ごとの番号。2回届いても、2回目を受け付けないために使う | [ロードバランサを作る（1台では足りない）](../advanced/03-net/05-lb.md) |
| <span class="term-star">★</span>権威 DNS・キャッシュ DNS | 答えの持ち主 / 代わりに調べて、答えを覚えておく DNS | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| <span class="term-star">★</span>TTL | 答えをキャッシュしてよい時間（秒） | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| <span class="term-star">★</span>NXDOMAIN | その名前はない、という答え。これもキャッシュされる | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| <span class="term-star">★</span>DNSSEC | 答えに署名を付け、途中で書きかえられていないかを確かめるしくみ | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| <span class="term-star">★</span>SPF・DKIM・DMARC | 送ってきた IP / メールの署名 / From とそろっているかと、だめなときの扱い | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| ☆組織のドメイン | `mail.shop.example` の `shop.example` のような、登録された単位のドメイン | [DNSを深く知る（引っ越しの日に古い店へ行く）](../advanced/03-net/06-dns.md) |
| <span class="term-star">★</span>接頭辞（プレフィックス） | `2001:db8:4b00::/48` のような、アドレスのまとまり。`/48` は上の48ビットが同じ、という意味 | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| <span class="term-star">★</span>AS | ISP や大きな会社など、1つの決まりで管理されるネットワーク。番号（AS 番号）を持つ | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| <span class="term-star">★</span>BGP | AS どうしが、接頭辞への経路（AS の道）を伝え合うしくみ | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| <span class="term-star">★</span>いちばん長い一致 | 宛先に合う経路が複数あるとき、いちばん細かい（長い）接頭辞を使う決まり | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| ☆マルチホーム | 2つ以上の ISP につなぐこと | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| ☆RPKI | 接頭辞を出してよい AS を、署名つきの証明（ROA）で示すしくみ | [IPv6と経路の交換（お店の回線を2本にする）](../advanced/03-net/07-ipv6-bgp.md) |
| <span class="term-star">★</span>MTU | 1つのリンクで送れる IP パケットの最大の大きさ | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |
| <span class="term-star">★</span>MSS | TCP の1つのパケットに入れる中身の最大の大きさ。SYN で相手に伝える | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |
| <span class="term-star">★</span>経路 MTU 探索（PMTUD） | ICMP の知らせを受けて、経路を通れる大きさに合わせるしくみ | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |
| <span class="term-star">★</span>ブラックホール | ICMP が届かず、大きいパケットだけが黙って消える状態 | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |
| ☆MSS の書きかえ（MSS クランプ） | ルーターが SYN の MSS を小さく書きかえ、最初から小さいパケットで送らせること | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |
| ☆ポストモーテム | 障害のあとに書く報告。誰かを責めず、事実・原因・再発の防止をまとめる | [レビュー：通信の障害（1店だけメニューが届かない）](../advanced/03-net/08-incident.md) |

## 04 プログラミング

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>プロファイラ | プログラムのどこで時間を使っているかを測る道具 | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| <span class="term-star">★</span>決定的なプロファイリング | 関数の出入りを全部記録して測ること（cProfile） | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| <span class="term-star">★</span>サンプリング | 決まった間隔で、今どこを動いているかをのぞいて数えること | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| <span class="term-star">★</span>フレームグラフ | 呼び出しの積み重ねを、四角の幅で回数の多さを表して並べた図 | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| ☆tottime・cumtime | その関数だけの時間 / 中の関数も含めた時間 | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| ☆ホットスポット | 時間の多くを使っている、限られた場所 | [プロファイリング（どこが遅いか分からない）](../advanced/04-prog/01-profile.md) |
| <span class="term-star">★</span>参照の数え方 | ものを指している参照の数を数え、0になったら片づけるしくみ | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| <span class="term-star">★</span>GC（ガベージコレクション） | 輪になった参照など、どこからもたどれないものを見つけて片づけるしくみ | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| <span class="term-star">★</span>ジェネレータ | `yield` で値を1つずつ渡し、次を頼まれるまで止まっている関数 | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| <span class="term-star">★</span>`__slots__` | クラスの属性を前もって決め、`__dict__` を作らせない書き方 | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| ☆弱い参照（weakref） | 参照の数に入らない参照。輪を作らずに、相手を指せる | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| ☆OOM（Out Of Memory） | メモリが足りなくなること。コンテナの上限を超えると、カーネルがプロセスを止める | [メモリの使われ方（集計でメモリがあふれる）](../advanced/04-prog/02-memory.md) |
| <span class="term-star">★</span>ハッシュの衝突 | 違うキーが、同じ場所（同じハッシュ値）になること | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| <span class="term-star">★</span>ヒープ | 親が子以下になるように並べた木。いちばん小さいものが根にある | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| <span class="term-star">★</span>二分探索木 | 左に小さいもの、右に大きいものを置く木。つり合いが崩れると遅くなる | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| ☆負荷率 | ハッシュ表の場所のうち、使っている割合。大きいとぶつかりやすい | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| ☆墓石（トゥームストーン） | 開番地法で消したところに置く印。探すときは通りすぎ、入れるときは使い直す | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| ☆トリープ | キーでは二分探索木、乱数の優先度ではヒープになる木。平均して低い木になる | [データ構造を選ぶ（検索が遅い）](../advanced/04-prog/03-structures.md) |
| <span class="term-star">★</span>クイックソート | ピボットより小さい組と大きい組に分けて、それぞれを並べる方法 | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| <span class="term-star">★</span>空間計算量 | 入力の大きさに対して、余分に使うメモリがどう増えるか | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| <span class="term-star">★</span>最悪計算量 | いちばん運の悪い入力のときの、手間の増え方 | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| ☆安定な並べ替え | 同じ値どうしの、元の順を保つ並べ替え | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| ☆ピボット | クイックソートで、分ける基準にする要素 | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| ☆3つに分ける | ピボットより小さい・等しい・大きいに分ける。同じ値が多いときに速い | [アルゴリズムと計算量（並べ替えが急に遅い）](../advanced/04-prog/04-algo.md) |
| <span class="term-star">★</span>ジェネリクス | 型を引数のように受け取り、中身の型を伝える関数やクラス | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| <span class="term-star">★</span>Protocol | 形（持っているメソッドと型）で決まる型。継承しなくてよい | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| ☆段階的な型付け | 型のあるところだけを調べ、少しずつ型を広げていく考え方 | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| ☆Any | どんな型とも行き来できる型。そこでは何も調べられない | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| ☆TypedDict | キーごとに値の型を決めた辞書の型 | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| ☆型の絞り込み | `if m is None` などのあとで、mypy が型を狭くすること | [型を使いこなす（大きなコードに型を入れる）](../advanced/04-prog/05-types.md) |
| ☆字句解析 | 文字の並びを、名前・数・記号などの字句に分けること | [小さな言語を作る（割引のルールを店舗で書きたい）](../advanced/04-prog/06-dsl.md) |
| ☆構文解析 | 字句の並びを、文法にしたがって構文の木にすること | [小さな言語を作る（割引のルールを店舗で書きたい）](../advanced/04-prog/06-dsl.md) |
| ☆構文の木（AST） | 式の組み立てを木の形で表したもの。計算の順番が形で決まる | [小さな言語を作る（割引のルールを店舗で書きたい）](../advanced/04-prog/06-dsl.md) |
| ☆再帰下降の構文解析 | 文法の1行を1つの関数にして、呼び合いながら読む方法 | [小さな言語を作る（割引のルールを店舗で書きたい）](../advanced/04-prog/06-dsl.md) |
| ☆DSL | ある仕事のためだけに作る、小さな言語 | [小さな言語を作る（割引のルールを店舗で書きたい）](../advanced/04-prog/06-dsl.md) |
| <span class="term-star">★</span>モック | 本物の代わりに置き、呼ばれ方を記録・確認するもの | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| <span class="term-star">★</span>プロパティベーステスト | でたらめに作った多くの入力で、成り立つべき性質を確かめるテスト | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| <span class="term-star">★</span>ミューテーションテスト | コードをわざと少し変えて、テストが失敗するか（気づくか）を確かめる方法 | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| ☆フェイク | 本物と同じように動く、軽い代わり（メモリのデータベースなど） | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| ☆縮小（シュリンク） | 崩れた入力を、崩れたまま小さくしていくこと | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| ☆ミューテーションスコア | 変えたもののうち、テストが失敗した（倒した）割合 | [テストの戦略（テストがあるのに壊れる）](../advanced/04-prog/07-testing.md) |
| <span class="term-star">★</span>依存の向き | どの部品がどの部品を使う（import する）か。変わりにくいものへ向ける | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| <span class="term-star">★</span>層 | 部品を役目ごとにまとめ、上から下へだけ使ってよいとする決まり | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| <span class="term-star">★</span>依存性の逆転 | 手順が本物を直接使わず、口（抽象）を使い、本物が口に合わせること | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| ☆循環 import | モジュールどうしがお互いを import していること | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| ☆組み立てる場所 | 本物の部品をつないで、使える形にする1か所（ここでは `main`） | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| ☆境界を守るテスト | 層や依存の決まりが守られているかを、毎回のテストで確かめること | [設計の原則と層（変更のたびに全部壊れる）](../advanced/04-prog/08-design.md) |
| <span class="term-star">★</span>wheel | 入れるだけで使える形に組み立てたパッケージ（中身は zip） | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| <span class="term-star">★</span>pyproject.toml | 名前・版・依存・組み立て係などを書く、プロジェクトの設定ファイル | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| <span class="term-star">★</span>依存の解決 | 頼まれた条件をすべて満たす、パッケージの版の組み合わせを探すこと | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| ☆ビルドバックエンド | pyproject.toml の指定で pip が呼ぶ、wheel を組み立てる係 | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| ☆メタデータ | パッケージの名前・版・要る Python・依存などの情報 | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| ☆Semantic Versioning | 版の番号の変え方で、互換があるかを伝える約束 | [配布できるパッケージ（社内で共通の部品を配る）](../advanced/04-prog/09-package.md) |
| <span class="term-star">★</span>レガシーコード | テストがなく、変えるのが怖い古いコード | [レガシーコードを安全に変える（誰も触れない古いコード）](../advanced/04-prog/10-legacy.md) |
| <span class="term-star">★</span>ゴールデンマスター | 今の動き（出力・例外・書き出し）をたくさんの入力で記録し、変更のあとに見比べるテスト | [レガシーコードを安全に変える（誰も触れない古いコード）](../advanced/04-prog/10-legacy.md) |
| <span class="term-star">★</span>継ぎ目 | コードを書きかえずに、動きを外から差しかえられる場所 | [レガシーコードを安全に変える（誰も触れない古いコード）](../advanced/04-prog/10-legacy.md) |
| ☆特性テスト | 「正しい動き」ではなく「今の動き」を確かめるテスト。ゴールデンマスターもその1つ | [レガシーコードを安全に変える（誰も触れない古いコード）](../advanced/04-prog/10-legacy.md) |
| ☆リファクタリング | 外から見た動きを変えずに、中の形を良くすること | [レガシーコードを安全に変える（誰も触れない古いコード）](../advanced/04-prog/10-legacy.md) |

## 05 Git

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>オブジェクト | Git が中身を保存する単位。ブロブ・ツリー・コミット・タグ。中身のハッシュが ID になる | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| <span class="term-star">★</span>コミット | ツリー（その時点の全体）・親・作者・時刻・メッセージを書いたオブジェクト | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| <span class="term-star">★</span>参照 | コミットの ID を書いた名札。ブランチ・タグ・HEAD | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| ☆ブロブ | ファイルの中身だけのオブジェクト | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| ☆ツリー | フォルダ1つ分の、名前・mode・ID の並び | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| ☆パックファイル | たくさんのオブジェクトを1つにまとめ、似たものを差分で持つファイル。`git gc` などで作る | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| ☆reflog | 参照がどこを指してきたかの記録。消したブランチの先も、しばらくここから戻せる | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| ☆マージベース | 2つのコミットのいちばん近い共通の祖先。3方向のマージの基準になる | [Gitの中身（コミットとは何か）](../advanced/05-git/01-internals.md) |
| <span class="term-star">★</span>鍵の無効化・取りかえ | 漏れた鍵を使えなくし、新しい鍵を出すこと（ローテーション） | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| <span class="term-star">★</span>履歴の書きかえ | 過去のコミットを作り直すこと。ID が変わるので、ほかの人のクローンと合わなくなる | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| <span class="term-star">★</span>force push | 共有のリポジトリのブランチを、つながっていない履歴で上書きすること。`--force-with-lease` は、相手のブランチが自分の知っている位置のときだけ上書きする | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| ☆プッシュ保護 | push の中に秘密があると、受け取る前に止めるしくみ（GitHub などにある） | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| ☆git filter-repo | 履歴を書きかえる道具。git の説明でも filter-branch の代わりにすすめられている（この教材では入れずに、自分で作る） | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| ☆エントロピー | 文字列のでたらめさ。秘密らしい文字列を見分ける手がかり | [事故への対応（秘密の鍵をpushした）](../advanced/05-git/02-leak.md) |
| <span class="term-star">★</span>bisect | 良いコミットと悪いコミットのあいだを半分ずつ調べ、最初の悪いコミットを探すこと | [bisectとブランチ戦略（いつから遅くなった？）](../advanced/05-git/03-bisect.md) |
| <span class="term-star">★</span>トランクベース開発 | みんなが1本のブランチ（trunk）で協力し、長く生きるブランチを作らない進め方。ブランチを作るなら短く | [bisectとブランチ戦略（いつから遅くなった？）](../advanced/05-git/03-bisect.md) |
| <span class="term-star">★</span>squash マージ | ブランチの変更を、1つのコミットにまとめて入れること | [bisectとブランチ戦略（いつから遅くなった？）](../advanced/05-git/03-bisect.md) |
| ☆機能フラグ | 入れたコードの機能を、設定で入れたり切ったりするしくみ。未完成の機能を main に入れたまま隠せる | [bisectとブランチ戦略（いつから遅くなった？）](../advanced/05-git/03-bisect.md) |
| ☆退行 | 前はできていたことが、変更でできなくなる（遅くなる）こと | [bisectとブランチ戦略（いつから遅くなった？）](../advanced/05-git/03-bisect.md) |
| <span class="term-star">★</span>Rulesets | ブランチやタグへの決まり（消せない・force push できない・署名が要るなど）を、名前を付けてまとめたもの（GitHub） | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| <span class="term-star">★</span>コミットの署名 | コミットを秘密鍵で署名し、誰が書いたかを公開鍵で確かめられるようにすること。Git は GPG のほか SSH の鍵も使える | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| <span class="term-star">★</span>セマンティック バージョニング | 版を MAJOR.MINOR.PATCH で表し、互換性のない変更で MAJOR、機能の追加で MINOR、直しで PATCH を上げる決まり | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| ☆pre-receive | push を受けたとき、参照を更新する前に動くフック。0 以外で終わると push 全体を断る | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| ☆Conventional Commits | `feat(範囲): 説明` のような、決まった形のコミットメッセージ。`!` や `BREAKING CHANGE:` で互換性のない変更を表す | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| ☆allowed_signers | 署名を確かめるときに使う、許した人の名前と公開鍵の一覧のファイル | [Rulesets・署名・リリース（リリースの事故）](../advanced/05-git/04-release.md) |
| <span class="term-star">★</span>積み重ねたプルリクエスト（stacked PR） | 大きな変更を、前のプルリクエストのブランチの上に次を作る形で、小さく順に出すこと | [設計レビューと大きなPR（3,000行のプルリクエスト）](../advanced/05-git/05-review.md) |
| <span class="term-star">★</span>影響の範囲 | 変更で動きが変わりうる場所。呼んでいる側・データの形・設定・利用者まで含めて考える | [設計レビューと大きなPR（3,000行のプルリクエスト）](../advanced/05-git/05-review.md) |
| ☆linguist-generated | `.gitattributes` に書く印。自動で作ったファイルを表し、GitHub は差分で最初は畳む | [設計レビューと大きなPR（3,000行のプルリクエスト）](../advanced/05-git/05-review.md) |
| ☆名前の変更の検出 | `git diff -M`。中身がよく似た「消したファイル」と「足したファイル」の組を、名前の変更とみなす | [設計レビューと大きなPR（3,000行のプルリクエスト）](../advanced/05-git/05-review.md) |
| ☆抽象構文木（AST） | プログラムの文の組み立てを木の形で表したもの。空白や書き方の違いは消え、意味の違いが残る | [設計レビューと大きなPR（3,000行のプルリクエスト）](../advanced/05-git/05-review.md) |

## 06 Web

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>LCP（Largest Contentful Paint） | いちばん大きい画像や文字のかたまりが描かれた時刻 | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| <span class="term-star">★</span>INP（Interaction to Next Paint） | 操作のあと、次に画面が描かれるまでの時間 | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| <span class="term-star">★</span>CLS（Cumulative Layout Shift） | 思いがけないレイアウトのずれの、いちばん大きいまとまりの合計 | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| <span class="term-star">★</span>描画を止める（render-blocking） | それがそろうまで、ブラウザが画面を描かないこと | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| ☆75パーセンタイル | 小さい順に並べて、4分の3のところの値 | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| ☆ラボのデータ・フィールドのデータ | 決まった環境で測った値 / 利用者のブラウザで集めた値 | [ブラウザの中で起きること（表示の速さとCore Web Vitals）](../advanced/06-web/01-browser.md) |
| <span class="term-star">★</span>共有キャッシュ・自分だけのキャッシュ | CDN や途中の中継のように、たくさんの人に返すキャッシュ / ブラウザやアプリの中のキャッシュ | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| <span class="term-star">★</span>Cache-Control | 返事をしまってよいか、何秒使ってよいかを書くヘッダー | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| <span class="term-star">★</span>ETag・304 | 中身の目印 / 「中身は変わっていない」という、中身なしの返事 | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| <span class="term-star">★</span>CDN・エッジ | 世界中に置いた共有キャッシュ / 使う人に近い入口 | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| <span class="term-star">★</span>Vary | どのリクエストのヘッダーごとに、別々にしまうか | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| ☆パージ | CDN にしまった返事を消すこと | [HTTPキャッシュとCDN（メニューの画像が重い）](../advanced/06-web/02-cache.md) |
| <span class="term-star">★</span>カーソル（ページ分け） | 「どの続きから」を表す文字列。offset の代わりに使う | [APIの設計（古いアプリが壊れた）](../advanced/06-web/03-api.md) |
| <span class="term-star">★</span>Problem Details | エラーを `type`・`title`・`status` などの決まった JSON で返す形 | [APIの設計（古いアプリが壊れた）](../advanced/06-web/03-api.md) |
| <span class="term-star">★</span>後方互換 | 新しい版にしても、古い使い方がそのまま動くこと | [APIの設計（古いアプリが壊れた）](../advanced/06-web/03-api.md) |
| ☆Deprecation・Sunset | もう使わないでほしい / いつ止めるか、を伝えるヘッダー | [APIの設計（古いアプリが壊れた）](../advanced/06-web/03-api.md) |
| <span class="term-star">★</span>OAuth 2.0・OpenID Connect | 「何をしてよいか」をトークンで渡すしくみ / その上で「誰か」を ID トークンで伝えるしくみ | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| <span class="term-star">★</span>認可コードフロー・PKCE | code をブラウザで受け取り、裏の通信でトークンに換える流れ / code を盗まれても換えられないようにする仕組み | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| <span class="term-star">★</span>アクセストークン・リフレッシュトークン | API を使うための短い期限のトークン / アクセストークンを取り直すためのトークン | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| <span class="term-star">★</span>ID トークン・JWT | 「誰がログインしたか」を伝える、署名つきの JSON / その形式 | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| <span class="term-star">★</span>state・nonce | 自分が始めたログインかを確かめる値 / ID トークンの使い回しを見つける値 | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| ☆リフレッシュトークンの入れかえ | 使うたびに新しいものに換え、古いものが使われたら盗まれたとみなす | [OAuth 2.0とOpenID Connect（会員のログインを外に任せる）](../advanced/06-web/04-oauth.md) |
| <span class="term-star">★</span>多要素認証 | 知っているもの・持っているもの・本人の体など、種類の違う確かめを組み合わせること | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| <span class="term-star">★</span>TOTP | 時刻から作る、30秒ごとに変わるワンタイムパスワード | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| <span class="term-star">★</span>パスキー・WebAuthn | サイトごとの鍵の組でログインするしくみ / そのためのブラウザの決まり | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| <span class="term-star">★</span>フィッシング | にせのサイトに誘い、パスワードやコードを入れさせる攻撃 | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| <span class="term-star">★</span>パスワードリスト攻撃 | ほかのサイトからもれたパスワードで、まとめてログインを試す攻撃 | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| ☆signCount | 署名のたびに増える数。写された鍵に気づく手がかり | [パスキーと多要素認証（パスワードの使い回し）](../advanced/06-web/05-passkey.md) |
| <span class="term-star">★</span>ポーリング・ロングポーリング | 決まった間隔で聞くこと / 知らせが出るまで返事を待たせること | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| <span class="term-star">★</span>SSE（Server-Sent Events） | 1本の HTTP の返事で、サーバーからイベントを流し続けるしくみ | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| <span class="term-star">★</span>WebSocket | HTTP で握手したあと、両方向にフレームを送り合うしくみ | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| <span class="term-star">★</span>Last-Event-ID | SSE でつなぎ直すとき、最後に受け取った番号を伝えるヘッダー | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| ☆ハートビート | 接続が生きているかを、決まった間隔で確かめること（ping・コメントの行） | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| ☆マスク | WebSocket で、クライアントが中身を4バイトの鍵で XOR すること | [リアルタイム通信（WebSocketとSSE）](../advanced/06-web/06-realtime.md) |
| <span class="term-star">★</span>型の共有 | API の形（schema）から型を作り、画面とサーバーで同じものを使うこと | [画面を部品に分ける（APIの型を共有する）](../advanced/06-web/07-components.md) |
| <span class="term-star">★</span>key | 一覧の項目に付ける、変わらない名前。並べかえても対応が取れる | [画面を部品に分ける（APIの型を共有する）](../advanced/06-web/07-components.md) |
| ☆差分（diff） | 前の画面と後の画面の違いを、最小の操作にすること | [画面を部品に分ける（APIの型を共有する）](../advanced/06-web/07-components.md) |
| ☆`any` | 型の確かめを止める型。使うと、変更の知らせが消える | [画面を部品に分ける（APIの型を共有する）](../advanced/06-web/07-components.md) |
| <span class="term-star">★</span>役割と名前 | アクセシビリティの木で、部品が何で、何と呼ぶか。画面読み上げとテストの手がかり | [E2Eテストとアクセシビリティ](../advanced/06-web/08-e2e-a11y.md) |
| <span class="term-star">★</span>自動で待つ | 部品が操作できるまで待ってから操作すること。決めた秒だけ待つのとは違う | [E2Eテストとアクセシビリティ](../advanced/06-web/08-e2e-a11y.md) |
| <span class="term-star">★</span>不安定なテスト | 同じコードで、通ったり落ちたりするテスト（flaky テスト） | [E2Eテストとアクセシビリティ](../advanced/06-web/08-e2e-a11y.md) |
| ☆`aria_snapshot` | Playwright で、アクセシビリティの木を YAML で書き出す機能 | [E2Eテストとアクセシビリティ](../advanced/06-web/08-e2e-a11y.md) |
| ☆フォーカスの順 | Tab キーで部品を移る順 | [E2Eテストとアクセシビリティ](../advanced/06-web/08-e2e-a11y.md) |

## 07 データベース

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>実行計画 | データベースが問い合わせをどんな手順（読む方法・つなぐ方法・並べ方）で実行するかを、節の木で表したもの | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| <span class="term-star">★</span>統計（プランナーの統計） | 列の値の分かれ方の見本。行の数の見積もりに使う。`ANALYZE` で取る | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| <span class="term-star">★</span>複合索引 | 2つ以上の列を順に並べた索引。等しいで比べる列を先に置くと、読む範囲が狭くなる | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| ☆Seq Scan・Index Scan・Bitmap Heap Scan | 表を全部読む・索引で1行ずつ引く・索引で場所を集めてからまとめて読む | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| ☆Nested Loop・Hash Join | 外側の1行ごとに内側を探すつなぎ方・片方を表（ハッシュ）にしてつなぐ方法 | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| ☆work_mem | 並べ替えやハッシュが1つの操作で使えるメモリの上限（既定 4MB）。超えるとディスクを使う | [実行計画を読む（売上の画面が遅い）](../advanced/07-db/01-explain.md) |
| <span class="term-star">★</span>B+木 | 1つの節に多くの鍵を持ち、値は葉だけに置き、葉どうしを横につないだ木。データベースの索引の基本の形 | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| <span class="term-star">★</span>分割（ページの分割） | 節があふれたとき2つに分け、親に道しるべの鍵を足すこと | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| <span class="term-star">★</span>詰まり具合（フィルファクタ） | ページの中で、鍵が使っている割合。低いと、同じ件数でもページが増え、索引が大きくなる | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| ☆高さ | 根から葉までの段の数。1回の検索で読む節の数 | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| ☆UUID v7 | 先頭に時刻を入れた UUID。作った順にほぼ並ぶ。PostgreSQL 18 には `uuidv7()` がある | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| ☆REINDEX | 索引を作り直すこと。すき間の増えた索引を小さくできる | [B木を作る（索引とは何か）](../advanced/07-db/02-btree.md) |
| <span class="term-star">★</span>ウィンドウ関数 | 行を減らさずに、ある行のまわりの行（窓）を使って計算する関数。`over (…)` を付けて書く | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| <span class="term-star">★</span>枠（フレーム） | 窓の中で、今の行の計算に使う行の範囲。`rows between …` は行の数で、既定の `range` は並びの値で決める | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| <span class="term-star">★</span>WITH（共通テーブル式） | 問い合わせに名前を付けて、次の問い合わせから表のように使う書き方。`with recursive` で木をたどれる | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| ☆ピア | 並び（order by）の値が同じ行どうし。既定の枠では、ピアは同じ値になる | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| ☆PARTITION BY | 窓を区切る列。店ごと・会員ごとに、別々に計算する | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| ☆カレンダーの表 | 日付を1日1行で並べた表。記録のない日を埋めるのに使う | [ウィンドウ関数とWITH（前日比と順位を出したい）](../advanced/07-db/03-window.md) |
| <span class="term-star">★</span>行のロック | 書いている行に、確定か取り消しまでかかる鍵。同じ行を書く別のトランザクションは待つ | [ロックとデッドロック（同時の注文で在庫が合わない）](../advanced/07-db/04-lock.md) |
| <span class="term-star">★</span>なくなる更新 | 2人が同じ値を読んで計算し、あとから書いたほうが先の書きこみを上書きしてしまうこと | [ロックとデッドロック（同時の注文で在庫が合わない）](../advanced/07-db/04-lock.md) |
| ☆SELECT … FOR UPDATE | 読むときから、その行にロックをかける書き方 | [ロックとデッドロック（同時の注文で在庫が合わない）](../advanced/07-db/04-lock.md) |
| ☆書きこみのゆがみ | 2人が同じ前提を読み、別々の行を書いた結果、前提が崩れること | [ロックとデッドロック（同時の注文で在庫が合わない）](../advanced/07-db/04-lock.md) |
| ☆直列化可能 | 同時に動いた結果が、どれかの順に1つずつ実行した結果と同じであること | [ロックとデッドロック（同時の注文で在庫が合わない）](../advanced/07-db/04-lock.md) |
| <span class="term-star">★</span>MVCC | 行の版をいくつも持ち、トランザクションごとに見える版を変える仕組み。読む人と書く人がお互いを待たない | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| <span class="term-star">★</span>スナップショット | ある時点で、どのトランザクションが終わっていたかの記録。見える版を決める | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| <span class="term-star">★</span>VACUUM | もう誰にも見えない版の場所を、使い回せるようにする処理 | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| ☆xmin・xmax | 版を作った・消したトランザクションの番号。PostgreSQL の見えない列 | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| ☆HOT 更新 | 索引の列を変えず、同じページに空きがあるときの更新。索引に新しい項目を足さない | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| ☆fillfactor | 表のページを、最初にどこまで詰めるかの割合。表の既定は 100 | [MVCCを作る（読む人が書く人を待たない）](../advanced/07-db/05-mvcc.md) |
| <span class="term-star">★</span>表のロックの強さ | ACCESS EXCLUSIVE は読みも書きも止める。SHARE は書きだけを止める。SHARE UPDATE EXCLUSIVE はどちらも止めない | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| <span class="term-star">★</span>段階的な変更（expand / contract） | 新しい形を足し、両方を使える期間をはさんでから、古い形を消す手順 | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| <span class="term-star">★</span>lock_timeout | ロックを待つ時間の上限。超えると文を取り消す（SQLSTATE `55P03`） | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| ☆表の書き直し | 表の全部の行を新しいファイルに書き直すこと。そのあいだ ACCESS EXCLUSIVE を持つ | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| ☆NOT VALID | 制約を、今ある行を確かめずに足す。あとで VALIDATE CONSTRAINT で確かめる | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| ☆書き移し（バックフィル） | 新しい列に、今ある行の値を入れること。小さく分けて、1回のトランザクションを短くする | [止めずに表を変える（列の名前を変えたい）](../advanced/07-db/06-migrate.md) |
| <span class="term-star">★</span>PITR | ベースバックアップに、保管した WAL を目標まで流して、ある時点の状態に戻すこと | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| <span class="term-star">★</span>ベースバックアップ | ある時点のデータベースの全体のコピー。PITR の出発点 | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| <span class="term-star">★</span>レプリカ | 主から WAL を受け取って、同じ変更を流し続けるデータベース。バックアップの代わりにはならない | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| ☆LSN | WAL の中の位置。`0/7E022DC0` のように書く。差を取るとバイト数になる | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| ☆RPO・RTO | 失ってもよいデータの時間（RPO）と、戻すまでにかかってよい時間（RTO）の目標 | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| ☆archive_timeout | 書きこみが少なくても、この秒数ごとに WAL を区切って保管させる設定 | [PITRとレプリカ（誤って消した10分前に戻す）](../advanced/07-db/07-pitr.md) |
| <span class="term-star">★</span>関数従属 | 列 A の値が決まると、列 B の値が1つに決まること。A → B と書く | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| <span class="term-star">★</span>第3正規形 | キーでない列が、キーの全体だけに従属する形。部分従属も推移従属もない | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| <span class="term-star">★</span>非正規化 | 読む速さのために、わざと同じ事実を2か所以上に持つこと | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| ☆候補キー | それで全部の列が決まる、いちばん小さい列の組 | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| ☆無損失分解 | 分けた表をつなぎ直すと、元の行の集合に戻る分け方 | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| ☆マテリアライズドビュー | 問い合わせの結果を表として保存したもの。作り直すまで古いまま | [正規形と、わざと崩す判断（集計が遅いので表を1つにしたい）](../advanced/07-db/08-normal.md) |
| <span class="term-star">★</span>WAL | 変更をデータに書く前に、変更の記録を先に追記するログ | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |
| <span class="term-star">★</span>LSM 木 | メモリの表にためて、キー順の不変なファイル（SSTable）として書き出し、あとでまとめ直す作り | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |
| ☆CRC32 | データから計算する 32 ビットの値。少しでも化けると値が変わり、壊れを見つけられる | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |
| ☆ブルームフィルタ | 「絶対にない」か「あるかも」かを、少しのビットで答える仕組み | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |
| ☆コンパクション | 複数の SSTable を1つにまとめ、古い値と消した印を捨てること | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |
| ☆書きこみの増幅 | 実際に書いたバイト数 ÷ 書きたかったデータの量 | [ストレージエンジンを作る（電源が落ちても消えないKVストア）](../advanced/07-db/09-storage.md) |

## 08 コンテナ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>名前空間 | プロセスから見える範囲（PID・ホスト名・ネットワーク・マウントなど）を分ける仕組み | [コンテナを自分で作る（コンテナは軽いVM？）](../advanced/08-virt/01-build.md) |
| <span class="term-star">★</span>overlayfs | 読むだけの層の上に書きこみの層を重ね、1つのファイルシステムに見せる仕組み | [コンテナを自分で作る（コンテナは軽いVM？）](../advanced/08-virt/01-build.md) |
| ☆copy up | 下の層のファイルを書くとき、まず上の層へ写すこと。overlayfs では、ふつうファイルの全体を写す | [コンテナを自分で作る（コンテナは軽いVM？）](../advanced/08-virt/01-build.md) |
| ☆whiteout | 下の層のファイルを消したことを、上の層で表す印 | [コンテナを自分で作る（コンテナは軽いVM？）](../advanced/08-virt/01-build.md) |
| ☆スロットリング | cgroup の CPU の割り当てを使い切って、区切りの残りのあいだ止められること | [コンテナを自分で作る（コンテナは軽いVM？）](../advanced/08-virt/01-build.md) |
| <span class="term-star">★</span>層（レイヤー） | イメージを作る、ファイルの変更のまとまり。足すことしかできない | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| <span class="term-star">★</span>マルチステージビルド | 複数の段（FROM）で作り、最後の段に必要なものだけを写すビルド | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| <span class="term-star">★</span>SBOM | ソフトウェアの部品表。イメージに入っているパッケージと、そのバージョンの一覧 | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| ☆digest | イメージの中身から計算した値（sha256）。中身が1バイト変われば変わる。タグと違い、付けかえられない | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| ☆ソースパッケージ | 1つのソースから作るパッケージのまとまり。脆弱性の情報は、ふつうこの単位 | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| ☆distroless | アプリと、それが動くのに要るものだけを入れたイメージ。パッケージの管理の道具やシェルを入れない | [イメージを守る（消したはずの秘密と、脆弱性の件数）](../advanced/08-virt/02-image.md) |
| <span class="term-star">★</span>Compose のファイルの重ね合わせ | 複数のファイルを前から順に重ね、1つの設定にすること | [Composeの環境分けと台数（本番と開発で設定が違う）](../advanced/08-virt/03-compose.md) |
| ☆プロファイル | 指定したときだけ使うサービスの印 | [Composeの環境分けと台数（本番と開発で設定が違う）](../advanced/08-virt/03-compose.md) |
| ☆変数の展開（interpolation） | Compose のファイルの `${…}` を、値で埋めること | [Composeの環境分けと台数（本番と開発で設定が違う）](../advanced/08-virt/03-compose.md) |
| ☆ネットワークの別名（alias） | ネットワークの中で、コンテナを呼べる名前。同じ別名を複数のコンテナに付けられる | [Composeの環境分けと台数（本番と開発で設定が違う）](../advanced/08-virt/03-compose.md) |
| <span class="term-star">★</span>コントローラ | 望む状態と今の状態を比べ、差を埋める動きをくり返すプログラム | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| <span class="term-star">★</span>宣言的 | 手順ではなく、望む状態を書くやり方。手順はコントローラが決める | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| <span class="term-star">★</span>ローリングアップデート | 古い版を少しずつ新しい版に入れかえ、止めずに版を上げるやり方 | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| ☆レベルトリガー | 出来事ではなく、今の状態を見て動くこと | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| ☆楽観的な排他 | 読んだときの版を付けて更新し、そのあいだに変わっていたら失敗にするやり方 | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| ☆CrashLoopBackOff | コンテナが落ち続け、再起動の前に待たされている状態 | [Kubernetesの中身（「宣言すると直る」の仕組み）](../advanced/08-virt/04-controller.md) |
| <span class="term-star">★</span>HPA | Horizontal Pod Autoscaler。CPU などの値と目標から、Deployment の台数を自動で決める仕組み | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| <span class="term-star">★</span>Helm チャート | テンプレートと既定の値をまとめたもの。値を入れてマニフェストを作り、リビジョンとして記録して入れる | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| <span class="term-star">★</span>Gateway API | Ingress の後を継ぐ入口の API。Gateway（入口）と HTTPRoute（振り分けの決まり）などに分かれる | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| ☆requests | コンテナのために確保してもらう量。HPA の使用率の分母になる | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| ☆安定化の窓 | 台数を減らす前に、過去の提案を見て待つ時間。既定は減らすとき 300 秒 | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| ☆カナリア | 新しい版へ、全体の一部だけを流して様子を見るやり方 | [Kubernetesを使いこなす（アクセスの山に耐える）](../advanced/08-virt/05-k8s.md) |
| <span class="term-star">★</span>ハイパーバイザ | VM を作り、CPU・メモリ・装置を VM ごとに分けて渡すソフトウェア | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |
| <span class="term-star">★</span>trap-and-emulate | 特権命令でトラップさせ、ハイパーバイザがゲストのぶんの状態でまねるやり方 | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |
| <span class="term-star">★</span>準仮想化 | ゲストが VM の中にいると知ったうえで、ハイパーバイザと協力するやり方（virtio など） | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |
| ☆VM exit | ゲストの実行が止まり、ハイパーバイザに戻ること。多いほど遅い | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |
| ☆入れ子のページング | ゲストの表とホストの表の2つを、CPU がたどってアドレスを変えること | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |
| ☆オーバーコミット | 物理の資源より多くを、VM に割り当てること | [仮想マシンとハイパーバイザ（コンテナとVMの使い分け）](../advanced/08-virt/06-vm.md) |

## 09 クラウド

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>可用性 | 使えた時間の割合。直列はかけ算、並列は 1 −（止まる割合のかけ算） | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| <span class="term-star">★</span>単一障害点（SPOF） | そこが止まると、全体が止まる部品や場所 | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| <span class="term-star">★</span>アベイラビリティゾーン | リージョンの中の、電源やネットワークが分かれたデータセンターのまとまり | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| ☆Well-Architected フレームワーク | 設計を6つの柱で見直すための、AWS の考え方と質問の集まり | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| ☆MTBF・MTTR | 壊れるまでの平均の時間・直すまでの平均の時間 | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| ☆カオスエンジニアリング | わざと障害を起こして、設計どおりに耐えるかを確かめること（12章でくわしく） | [設計をレビューする（6つの柱と可用性の計算）](../advanced/09-cloud/01-review.md) |
| <span class="term-star">★</span>明示的な拒否 | 当てはまる Deny があること。どこに Allow があっても拒否になる | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| <span class="term-star">★</span>リソースベースのポリシー | 対象（バケットなど）に付けるポリシー。Principal で、許す相手を書く | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| <span class="term-star">★</span>SCP（サービスコントロールポリシー） | 組織のアカウントで使える範囲の上限。権限を与えるものではない | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| ☆権限の境界 | ユーザーやロールの権限の上限。ID の方針との重なりだけが残る | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| ☆条件キー | 要求についての情報（接続元の IP・MFA・タグ・時刻など）。Condition で比べる | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| ☆ポリシーシミュレーター | ポリシーを、本当には操作せずに判定する AWS の道具 | [IAMの判定を作る（Condition・リソースポリシー・SCP）](../advanced/09-cloud/02-iam.md) |
| <span class="term-star">★</span>ステートフル・ステートレス | 通信の状態（許した流れ）を覚えて返事を通すか、毎回ルールだけで決めるか | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| <span class="term-star">★</span>ネットワーク ACL | サブネットの境のルール。番号の順に見て、最初に当たったものを使う | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| <span class="term-star">★</span>フローログ | 通信の流れ（5つ組・数・結果）の記録。中身は記録しない | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| ☆WAF | HTTP の要求の中身や数を見て、止めたり数えたりする仕組み | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| ☆一時的なポート | 接続する側が、その接続のために使うポート。返事の宛先になる | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| ☆レートベースのルール | 同じ相手からの要求が、窓の中で上限を超えたら当てはまるルール | [守りを重ねる（ネットワークACL・WAF・フローログ）](../advanced/09-cloud/03-layers.md) |
| <span class="term-star">★</span>OU（組織単位） | 組織の中で、アカウントをまとめる箱。SCP を箱ごとにかける | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| <span class="term-star">★</span>Transit Gateway | たくさんの VPC や VPN をつなぐ中継。経路の表で、どこからどこへ行けるかを決める | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| <span class="term-star">★</span>同期・非同期の複製 | 確定の前に複製の確認を待つか、待たずに送るか | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| ☆ブラックホールの経路 | 当てはまる通信を捨てる経路。行かせたくない宛先に使う | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| ☆パイロットライト・ウォームスタンバイ | 災害に備える案。DB だけ複製しておく／小さく動かしておく | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| ☆フェイルオーバー | 主が止まったとき、複製を主に昇格させて切りかえること | [複数のアカウントとリージョン](../advanced/09-cloud/04-regions.md) |
| <span class="term-star">★</span>費用の見積もり | 使う量 × 単価を項目ごとに足して、使う前に費用を出すこと | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |
| <span class="term-star">★</span>予算の知らせ | 実績や月末の予想が、決めた割合を超えたら知らせる仕組み | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |
| <span class="term-star">★</span>コスト配分タグ | 費用を env・team などで分けるための、資源の名札 | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |
| ☆NAT ゲートウェイ | 内側のサーバーが外へつなぐための中継。時間と処理した量で料金がかかる | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |
| ☆ゲートウェイエンドポイント | S3・DynamoDB へ、NAT を通らずに VPC からつなぐ道 | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |
| ☆FinOps | 費用を、技術・財務・事業の人が一緒に見て、使い方を決めていく考え方 | [費用の設計（見積もりと見張りの自動化）](../advanced/09-cloud/05-cost.md) |

## 10 DevOps

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>カナリアリリース | 一部のお客さんだけに新しい版を出し、残りと比べながら増やす出し方 | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| <span class="term-star">★</span>ブルーグリーンデプロイ | 同じ環境を2つ用意し、通信の行き先を切りかえる出し方。戻すときは切りかえを戻す | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| <span class="term-star">★</span>ロールバック | 新しい版をやめて、前の版に戻すこと | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| ☆比べる相手（コントロール） | カナリアと同じ時間に、古い版を使っているグループ | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| ☆スティッキー | 同じお客さんを、いつも同じ版に送ること | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| ☆広げてから縮める | データの形の変更を、足す → 両方使う → 消す、に分けて進めること | [デプロイの戦略（ブルーグリーンとカナリア）](../advanced/10-devops/01-deploy.md) |
| <span class="term-star">★</span>再利用するワークフロー | `workflow_call` で、ほかのワークフローから呼べるようにしたワークフロー | [ワークフローを育てる（速く・安く・必ず通る CI）](../advanced/10-devops/02-workflow.md) |
| <span class="term-star">★</span>必須のチェック | ブランチの保護で、通らないとマージできないようにしたチェック | [ワークフローを育てる（速く・安く・必ず通る CI）](../advanced/10-devops/02-workflow.md) |
| <span class="term-star">★</span>テストの分割（シャーディング） | テストをいくつかの組に分け、別々のランナーで同時に動かすこと | [ワークフローを育てる（速く・安く・必ず通る CI）](../advanced/10-devops/02-workflow.md) |
| ☆クリティカルパス | 順番につながった中で、いちばん長い道。全体の待つ時間を決める | [ワークフローを育てる（速く・安く・必ず通る CI）](../advanced/10-devops/02-workflow.md) |
| ☆キャッシュのキー | 中身（依存の一覧など）のハッシュから作る名前。中身が変われば、別のキーになる | [ワークフローを育てる（速く・安く・必ず通る CI）](../advanced/10-devops/02-workflow.md) |
| <span class="term-star">★</span>OIDC（OpenID Connect） | 発行者が署名したトークンで、身元を伝える仕組み。CI からクラウドへ、鍵を持たずにつなぐのに使う | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| <span class="term-star">★</span>JWT | `ヘッダー.中身.署名` の形のトークン | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| <span class="term-star">★</span>信頼ポリシー | ロールを使える相手と条件を決める IAM のポリシー | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| ☆JWKS | 発行者の公開鍵の一覧。`kid` で鍵を選ぶ | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| ☆短い資格情報 | 期限の短い鍵。漏れても、すぐ使えなくなる | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| ☆鍵のローテーション | 鍵を定期的に作り直し、古いものを使えなくすること | [鍵を持たずにつなぐ（OIDC と短い資格情報）](../advanced/10-devops/03-oidc.md) |
| <span class="term-star">★</span>モジュール | 何度も使う資源のまとまり。値を変数で受け取る | [Terraformを育てる（モジュール・引っ越し・CI での計画）](../advanced/10-devops/04-terraform.md) |
| <span class="term-star">★</span>moved ブロック | 資源の住所が変わったことを Terraform に伝え、作り直しを避ける書き方 | [Terraformを育てる（モジュール・引っ越し・CI での計画）](../advanced/10-devops/04-terraform.md) |
| <span class="term-star">★</span>状態ファイル（tfstate） | Terraform が管理している資源の記録 | [Terraformを育てる（モジュール・引っ越し・CI での計画）](../advanced/10-devops/04-terraform.md) |
| ☆import ブロック | 外で作った資源を、Terraform の管理に取りこむ書き方 | [Terraformを育てる（モジュール・引っ越し・CI での計画）](../advanced/10-devops/04-terraform.md) |
| ☆ドリフト | 設定と実際（または環境どうし）が、知らないうちにずれること | [Terraformを育てる（モジュール・引っ越し・CI での計画）](../advanced/10-devops/04-terraform.md) |
| <span class="term-star">★</span>来歴（provenance） | 成果物を、どこで・何から・どう作ったかの記録 | [ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）](../advanced/10-devops/05-supply.md) |
| <span class="term-star">★</span>依存の取り違え | 社内の部品と同じ名前の部品を公開の置き場に出し、入れさせる攻撃 | [ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）](../advanced/10-devops/05-supply.md) |
| ☆purl | 部品を表す URL の形（例：`pkg:pypi/django@1.11.1`） | [ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）](../advanced/10-devops/05-supply.md) |
| ☆SLSA | ビルドの守りの段階を決めた枠組み | [ソフトウェアのサプライチェーン（部品の一覧・署名・来歴）](../advanced/10-devops/05-supply.md) |
| <span class="term-star">★</span>ポリシーをコードで（Policy as Code） | 決まりを、機械が読めるルールとして書き、テストし、自動で確かめること | [ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）](../advanced/10-devops/06-policy.md) |
| <span class="term-star">★</span>強さの段階 | 警告だけ・上書きできる・必ず止める、の違い | [ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）](../advanced/10-devops/06-policy.md) |
| <span class="term-star">★</span>影の運用 | 新しいルールを、止めずに動かして、出た数と当たり外れを記録すること | [ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）](../advanced/10-devops/06-policy.md) |
| ☆precision と recall | 出たもののうち当たりの割合と、本当の問題のうち見つけた割合 | [ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）](../advanced/10-devops/06-policy.md) |
| ☆例外の届け | ルールに合わないものを、理由・承認・期限つきで通す記録 | [ポリシーをコードで（ルールをデータにし、テストし、少しずつ強める）](../advanced/10-devops/06-policy.md) |
| <span class="term-star">★</span>allow の一覧（許可リスト） | 許すものだけを並べ、それ以外は止める書き方 | [CIでClaude Codeを動かす（任せる範囲・権限・隔離）](../advanced/10-devops/07-ci-agent.md) |
| <span class="term-star">★</span>多重の守り | 入口・プロンプト・権限・隔離・出口のように、何重にも守ること | [CIでClaude Codeを動かす（任せる範囲・権限・隔離）](../advanced/10-devops/07-ci-agent.md) |
| <span class="term-star">★</span>headless の実行 | `claude -p` のように、対話なしで動かすこと | [CIでClaude Codeを動かす（任せる範囲・権限・隔離）](../advanced/10-devops/07-ci-agent.md) |
| ☆持ち出し（exfiltration） | 秘密を、外の受け取り手に送ること | [CIでClaude Codeを動かす（任せる範囲・権限・隔離）](../advanced/10-devops/07-ci-agent.md) |
| ☆is_error | 結果の JSON の、エラーで止まったかの印 | [CIでClaude Codeを動かす（任せる範囲・権限・隔離）](../advanced/10-devops/07-ci-agent.md) |

## 11 セキュリティ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>脅威モデリング | 作るものの図を描き、何がまずくなりうるかを挙げ、対処を決めて確かめる作業 | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| <span class="term-star">★</span>信頼の境界 | 内と外で信頼の度合いが変わる線。またぐ流れでは、受け取る側が確かめる | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| <span class="term-star">★</span>STRIDE | なりすまし・改ざん・否認・漏えい・妨害・昇格の頭文字。脅威を漏れなく考えるための分類 | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| ☆データの流れ図 | 外の人・処理・置き場・流れで、データの動きを描いた図。DFD | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| ☆否認 | したことを「していない」と言い逃れること。防ぐには、だれが・いつ、の記録が要る | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| ☆残るリスク | 対処したあとにも残る危険。受け入れるなら、だれが受け入れたかを記録する | [脅威モデリング（新機能の審査）](../advanced/11-sec/01-threat.md) |
| <span class="term-star">★</span>SQLインジェクション | 入力が SQL の文の一部として読まれ、思わない操作をされること | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| <span class="term-star">★</span>SSRF | サーバーに、攻撃者の指した先へ要求を出させること。社内やクラウドのメタデータが狙われる | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| <span class="term-star">★</span>CSRF | 別のページが、ログイン中の利用者のブラウザに、望まない要求を送らせること | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| <span class="term-star">★</span>XSS | 攻撃者の文字が、ページの中でスクリプトとして動くこと。DOM の XSS は、ブラウザの中の JavaScript が原因のもの | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| ☆SameSite | 別のサイトからの要求に Cookie を付けるかを決める属性。Strict・Lax・None | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| ☆CSP | ページで動かしてよいスクリプトなどを、ヘッダーでブラウザに伝えるしくみ | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| ☆nonce | 1回だけ使う値。CSP では、その値を付けた `script` だけを動かす | [Webの脆弱性を攻めて直す](../advanced/11-sec/02-web.md) |
| <span class="term-star">★</span>認証付きの暗号（AEAD） | 中身を隠すのと同時に、書きかえや付けかえを見つける暗号。AES-GCM が代表 | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| <span class="term-star">★</span>salt | パスワードごとに変える乱数。同じパスワードでも違うハッシュにし、表を使い回させない | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| <span class="term-star">★</span>封筒暗号 | データの鍵（DEK）を、鍵を包む鍵（KEK）で暗号化して保存するやり方 | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| ☆AAD | 暗号化しないが、タグで確かめる関連データ | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| ☆ECB | ブロックを1つずつ同じ鍵で暗号化するモード。同じ平文は同じ暗号文になる | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| ☆ブラインドインデックス | 暗号化した値を探すための、鍵付きの HMAC の索引 | [暗号を正しく使う](../advanced/11-sec/03-crypto.md) |
| <span class="term-star">★</span>BOLA | オブジェクトのレベルの認可の穴。id を変えると、権限のないデータに届く | [認可の設計](../advanced/11-sec/04-authz.md) |
| <span class="term-star">★</span>RBAC | 役割で、してよい操作を決める認可 | [認可の設計](../advanced/11-sec/04-authz.md) |
| <span class="term-star">★</span>ABAC | 主体・対象・操作・環境の属性の条件で決める認可 | [認可の設計](../advanced/11-sec/04-authz.md) |
| <span class="term-star">★</span>deny by default | 決まりに書いていないことは、すべて断ること | [認可の設計](../advanced/11-sec/04-authz.md) |
| ☆ReBAC | 主体と対象の関係をたどって決める認可 | [認可の設計](../advanced/11-sec/04-authz.md) |
| ☆BFLA | 機能のレベルの認可の穴。してはいけない操作を呼べる | [認可の設計](../advanced/11-sec/04-authz.md) |
| <span class="term-star">★</span>SSH証明書 | CA が公開鍵に署名したもの。期限・principals・serial を持つ | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| <span class="term-star">★</span>踏み台 | 社内のサーバーへの入口を1つにするサーバー。通るだけで、作業はしない | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| <span class="term-star">★</span>ProxyJump | 踏み台を通して、目的のサーバーへつなぐ ssh の機能（`-J`） | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| ☆principals | 証明書で入ってよいアカウントや役割の名前 | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| ☆KRL | 期限より前に無効にした証明書や鍵の一覧 | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| ☆ホストの証明書 | サーバーの鍵に CA が署名したもの。偽のサーバーを見破る | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| ☆FIDO2 | 秘密鍵をセキュリティキーの中に閉じこめ、タッチや PIN を求めるしくみ | [SSHの証明書と踏み台](../advanced/11-sec/05-ssh.md) |
| <span class="term-star">★</span>ゼロトラスト | ネットワークの場所で信じず、要求のたびに人・端末・決まりを確かめる考え方 | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| <span class="term-star">★</span>PEP | 利用者と資源の間で、決まりに従ってつなぐ・切るを行う所（入口） | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| <span class="term-star">★</span>マイクロセグメンテーション | ネットワークを資源ごとに細かく分け、決めた相手にしか届かないようにすること | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| ☆PDP | 決まりを見て、許すか断るかを決める所 | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| ☆端末の状態（ポスチャ） | OS のバージョン・暗号化・管理されているかなど、端末が安全かを示す情報 | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| ☆横の移動 | 乗っ取った機械から、同じネットワークのほかの機械へ広がること | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| ☆BeyondCorp | Google が社内のネットワークを特別扱いするのをやめ、アプリをインターネットに出した取り組み | [ゼロトラスト](../advanced/11-sec/06-zerotrust.md) |
| <span class="term-star">★</span>プロンプトインジェクション | 入力や資料の中の文で、AI に本来と違うことをさせる攻撃。直接と間接がある | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| <span class="term-star">★</span>エージェント | 言語モデルがツールの呼び出しを決め、外側のプログラムが実行して結果を返す、をくり返す仕組み | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| <span class="term-star">★</span>lethal trifecta | 個人の情報・外の人の文・外への通り道の3つを同時に持つ、危ない組み合わせ | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| ☆間接プロンプトインジェクション | Web・ファイル・メールなど、AI が読む資料に仕込まれた指示 | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| ☆システムプロンプト | アプリの作り手が、モデルに最初に渡す指示 | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| ☆ヒューマンインザループ | 危ない操作の前に、人の確認を待つこと | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| ☆出力の検査 | AI の答えを、画面に出す前や実行する前に確かめること | [AIのセキュリティ](../advanced/11-sec/07-ai.md) |
| <span class="term-star">★</span>インシデント対応 | セキュリティの事件が起きたときに、調べ・封じ込め・元に戻し・振り返る一連の仕事 | [インシデント対応](../advanced/11-sec/08-incident.md) |
| <span class="term-star">★</span>封じ込め | 被害が広がらないように、攻撃者の入口を閉じること | [インシデント対応](../advanced/11-sec/08-incident.md) |
| <span class="term-star">★</span>タイムライン | 複数の記録を、時刻をそろえて1本に並べたもの | [インシデント対応](../advanced/11-sec/08-incident.md) |
| ☆クレデンシャルスタッフィング | 別のサービスから漏れた名前とパスワードを、そのまま試すログインの攻撃 | [インシデント対応](../advanced/11-sec/08-incident.md) |
| ☆永続化 | 攻撃者が、あとからまた入れるように残す仕掛け（トークン・転送の決まりなど） | [インシデント対応](../advanced/11-sec/08-incident.md) |
| ☆証拠の保全 | 記録を写してハッシュを取り、書きかわっていないと示せるようにすること | [インシデント対応](../advanced/11-sec/08-incident.md) |
| ☆IoC | 攻撃の目印（IP・トークンの ID・転送先のアドレスなど） | [インシデント対応](../advanced/11-sec/08-incident.md) |

## 12 運用

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>SLO | サービスの良さの目標。SLI がこの値以上であることを目指す | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| <span class="term-star">★</span>エラーバジェット | 100% から SLO を引いた、失敗してよい量 | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| <span class="term-star">★</span>バーンレート | エラーバジェットを使う速さ。失敗の割合 ÷ (1 − SLO) | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| ☆SLI | サービスの良さを表す数。良いリクエストの割合など | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| ☆SLA | 利用者との約束。守れないときの返金などを含む | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| ☆適合率と再現率 | 鳴った知らせのうち本物の割合と、本物のうち鳴った割合 | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| ☆リセットの時間 | 直ってから、知らせが鳴りやむまでの時間 | [SLOとエラーバジェット](../advanced/12-ops/01-slo.md) |
| <span class="term-star">★</span>スパン | 1 つの作業の記録。始まり・終わり・親のスパンを持つ | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| <span class="term-star">★</span>トレース | 1 回のリクエストの、全部のスパンの集まり。同じ trace-id でつながる | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| <span class="term-star">★</span>伝搬 | コンテキスト（trace-id など）を、サービスの間で渡すこと | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| ☆traceparent | W3C Trace Context のヘッダー。version・trace-id・parent-id・flags | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| ☆自分だけの時間 | スパンの時間から、子のスパンが動いていた時間を引いたもの | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| ☆滝の図 | スパンを時間の横棒で並べた図。どこで時間を使ったかが見える | [OpenTelemetryと分散トレーシング](../advanced/12-ops/02-trace.md) |
| <span class="term-star">★</span>ヒストグラム | 値を区切りごとのバケツに数えた記録。足し合わせられる | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| <span class="term-star">★</span>分位点は平均できない | 各サーバーの p99 を平均しても、全体の p99 にはならない | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| <span class="term-star">★</span>区切り（バケツの境目） | 見積もりの細かさを決める。SLO の境目に置く | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| ☆サマリー | サーバーが自分で計算した分位点。足し合わせられない | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| ☆histogram_quantile | バケツの中を均等と考えて、分位点を見積もる Prometheus の関数 | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| ☆指数ヒストグラム | 区切りを一定の比で並べたヒストグラム。相対誤差がどこでも同じくらい | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| ☆scale | 指数ヒストグラムの細かさ。1 上げるとバケツの数が約 2 倍 | [ヒストグラムと分位点](../advanced/12-ops/03-histogram.md) |
| <span class="term-star">★</span>リトルの法則 | 中にいる数の平均 ＝ 1 秒あたりの件数 × 中にいる時間 | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| <span class="term-star">★</span>開いた型の負荷 | 返事を待たずに、決まった割合で送る試験。本物の利用者に近い | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| <span class="term-star">★</span>負荷を落とす | 限界に近づいたら、一部のリクエストを断って、残りを守ること | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| ☆利用率 | 係が働いている時間の割合 | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| ☆coordinated omission | 閉じた型の試験で、相手が遅いあいだ送るのも止まり、遅さが記録に残りにくいこと | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| ☆Erlang C | 係 c 人の待ち行列で、待たされる確率を求める式 | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| ☆再試行の予算 | 再試行してよい量の上限。再試行で負荷が増えすぎるのを防ぐ | [負荷試験とキャパシティ](../advanced/12-ops/04-load.md) |
| <span class="term-star">★</span>ふだんの状態の仮説 | 壊しても、外から測れる数字（良いリクエストの割合など）が保たれる、という予想 | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| <span class="term-star">★</span>影響の範囲（ブラストレディアス） | 実験や障害で影響を受ける利用者・リクエストの広さ。小さく始める | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| <span class="term-star">★</span>サーキットブレーカー | 失敗が続く相手への呼び出しを、しばらくすぐ断る仕組み | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| ☆半開 | ブレーカーが、試しに少しだけ通して、直ったかを確かめる状態 | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| ☆ジッター | 再試行の待つ時間に加える、でたらめさ。再試行が一度に集まるのを防ぐ | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| ☆機能を省いて返す | 大事でない機能が失敗しても、それを省いて応える作り方 | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| ☆止める条件 | 実験をすぐ止めて元に戻す、前もって決めた条件 | [カオスエンジニアリング](../advanced/12-ops/05-chaos.md) |
| <span class="term-star">★</span>インシデントコマンダー | 障害対応の指揮をとる人。全体を持ち、役割を決め、自分では直さない | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| <span class="term-star">★</span>まず止める | 原因を調べるより先に、影響を止める（戻す・切り離す） | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| <span class="term-star">★</span>責めない振り返り | 人を責めず、障害に寄与した仕組みの原因を見つけ、直すための振り返り | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| ☆フリーランス | 指揮に従わず、勝手にシステムを変えること | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| ☆生きた状況のメモ | 今の状況・決めたこと・次にすることを、常に新しく保つメモ | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| ☆引継ぎ | 指揮などの役割を、言葉ではっきり渡し、返事をもらうこと | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| ☆やること（アクションアイテム） | 振り返りで決める、担当と期限のある改善の作業 | [インシデントの指揮](../advanced/12-ops/06-incident.md) |
| <span class="term-star">★</span>保持期間 | ログを残しておく期間。過ぎたら消すか、安い置き場所に移す | [ログの保持と費用](../advanced/12-ops/07-logcost.md) |
| <span class="term-star">★</span>リクエストごとのサンプリング | リクエストの ID で残すかを決め、1 つのリクエストの行を、まとめて残すか捨てる | [ログの保持と費用](../advanced/12-ops/07-logcost.md) |
| <span class="term-star">★</span>重み（sample_rate） | 残した割合。数えるときは 1 / sample_rate 倍して、全体を見積もる | [ログの保持と費用](../advanced/12-ops/07-logcost.md) |
| ☆取り込みの量 | ログのサービスに送った量。多くのサービスで、料金のもとになる | [ログの保持と費用](../advanced/12-ops/07-logcost.md) |
| ☆監査のログ | だれが・いつ・何をしたかの記録。決まった期間は消さない | [ログの保持と費用](../advanced/12-ops/07-logcost.md) |

## 13 データ

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>列指向 | データを列ごとにまとめて置く形。要る列だけを読め、同じ型が並ぶので縮みやすい | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| <span class="term-star">★</span>行グループ | Parquet の中の、何万行かずつの区切り。列ごとに最小・最大などの統計を持つ | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| <span class="term-star">★</span>プッシュダウン | 条件や要る列を、ファイルを読む段階に押しこみ、読む量を減らすこと | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| ☆遅延評価（lazy） | 問い全体を見てから計画を立て、まとめて計算すること | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| ☆パーティション | 列の値（月など）でファイルやフォルダを分けて置くこと | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| ☆辞書エンコード | 同じ値が何度も出る列を、番号と辞書に置きかえて小さくすること | [大きなデータを速く（Parquet・Polars・DuckDB）](../advanced/13-data/01-fast.md) |
| <span class="term-star">★</span>スキーマの検証 | 列の名前・型・空・範囲・許す値などを、1 行ずつ確かめること | [データの品質を守る](../advanced/13-data/02-quality.md) |
| <span class="term-star">★</span>隔離（クアランティン） | 問題のある行を、捨てずに別の場所に分けておくこと。あとで調べ、直して戻せる | [データの品質を守る](../advanced/13-data/02-quality.md) |
| <span class="term-star">★</span>データの関所（品質ゲート） | 確かめた結果で、取りこむ・知らせる・止めるを決める仕組み | [データの品質を守る](../advanced/13-data/02-quality.md) |
| ☆データ契約 | 送る側と受け取る側で、データの形と中身の約束を文書にしたもの | [データの品質を守る](../advanced/13-data/02-quality.md) |
| ☆参照の整合性 | ある列の値が、別の表に本当にあること | [データの品質を守る](../advanced/13-data/02-quality.md) |
| ☆静かな壊れ方 | 形は正しいまま、中身が間違っていること。エラーで止まらない | [データの品質を守る](../advanced/13-data/02-quality.md) |
| <span class="term-star">★</span>DAG | 向きがあり、輪がないグラフ。仕事のつながりを表す | [ワークフローの道具](../advanced/13-data/03-workflow.md) |
| <span class="term-star">★</span>upstream_failed | 前の仕事が失敗したので、動かさなかった状態 | [ワークフローの道具](../advanced/13-data/03-workflow.md) |
| ☆trigger rule | 前の仕事の状態から、動かすかを決める条件 | [ワークフローの道具](../advanced/13-data/03-workflow.md) |
| ☆バックフィル | 過去の日の分を、まとめて動かすこと | [ワークフローの道具](../advanced/13-data/03-workflow.md) |
| <span class="term-star">★</span>p 値 | 本当は差がないとおいたとき、今の差かそれ以上が出る確率 | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| <span class="term-star">★</span>信頼区間 | 差がありそうな範囲。0 をはさむなら、差があるとは言えない | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| <span class="term-star">★</span>検出力・サンプルサイズ | 見つけたい差を見つける確率と、そのために要る人数 | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| ☆SRM | 割り当ての比が、決めた比とずれていること。実験の仕組みの不具合を示す | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| ☆多重比較 | たくさん検定すると、偶然の「有意」が増えること。Holm の方法などで直す | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| ☆目新しさの効果 | 新しいものが珍しいうちだけ、効果が大きく見えること | [A/Bテストと統計](../advanced/13-data/04-abtest.md) |
| <span class="term-star">★</span>季節調整 | 季節の波を外して、ほかの動きを見えるようにすること | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| <span class="term-star">★</span>トレンド | ゆっくりした伸びや減り。移動平均などで求める | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| <span class="term-star">★</span>季節ナイーブ | 1 つ前の季節の同じ位置の値を、予測にする方法。予測の比べる相手にする | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| ☆自己相関 | 自分をずらしたものとの相関。周期を見つけるのに使う | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| ☆バックテスト | 過去のある日を「今日」とみなし、それより前だけで予測して、答えと比べること | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| ☆MAD | 中央値からの離れの中央値。外れた値に強い、ばらつきの目安 | [時系列の分析](../advanced/13-data/05-timeseries.md) |
| <span class="term-star">★</span>イベント時刻・処理時刻 | できごとが起きた時刻と、それを処理した時刻 | [ストリーム処理](../advanced/13-data/06-stream.md) |
| <span class="term-star">★</span>ウォーターマーク | 「この時刻より前は、もう来ないはず」という目印。窓を閉じる合図になる | [ストリーム処理](../advanced/13-data/06-stream.md) |
| <span class="term-star">★</span>窓（ウィンドウ） | 終わりのない流れを、時間で区切ったもの。重ならない・重なる・セッション | [ストリーム処理](../advanced/13-data/06-stream.md) |
| ☆遅れの受けつけ | 窓を閉じたあとも、遅れたできごとを受けつけて、結果を出し直す時間 | [ストリーム処理](../advanced/13-data/06-stream.md) |
| ☆重複の除去 | 同じ番号の知らせを、1 回だけ数えること | [ストリーム処理](../advanced/13-data/06-stream.md) |
| ☆状態 | 途中の集計を覚えておくこと。遅れを長く受けつけるほど大きくなる | [ストリーム処理](../advanced/13-data/06-stream.md) |
| <span class="term-star">★</span>比例するインクの原則 | 塗った面積を、データの値に比例させること。棒は 0 から | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |
| <span class="term-star">★</span>KPI | 目的に向かっているかを見る、大事な数字。比べる相手と一緒に見せる | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |
| <span class="term-star">★</span>コントラスト比 | 文字と背景の明るさの比。1〜21。ふつうの文字は 4.5 以上 | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |
| ☆うそつき係数 | 見た目の差 ÷ データの差。1 なら正直（Tufte の考え方） | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |
| ☆直接ラベル | 凡例ではなく、線や棒の横に名前や値を書くこと | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |
| ☆強調色 | 言いたいところだけに付ける色。ほかは灰色にする | [ダッシュボードの見せ方](../advanced/13-data/07-dashboard.md) |

## 14 AI・機械学習

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>勾配ブースティング | 前の木たちの外れを、次の小さな木が当てることをくり返し、足し合わせて予測する方法 | [強いモデルと、正直な評価（勾配ブースティング・ハイパーパラメータ）](../advanced/14-aiml/01-boosting.md) |
| <span class="term-star">★</span>ハイパーパラメータ | 学習で決まる値とは別に、人が先に決める値（木の数・学習率・深さなど） | [強いモデルと、正直な評価（勾配ブースティング・ハイパーパラメータ）](../advanced/14-aiml/01-boosting.md) |
| <span class="term-star">★</span>入れ子の交差検証 | 内側で設定を選び、外側の、選ぶのに使っていないデータで測る検証の方法 | [強いモデルと、正直な評価（勾配ブースティング・ハイパーパラメータ）](../advanced/14-aiml/01-boosting.md) |
| <span class="term-star">★</span>時間の順の検証 | 過去のデータで学習し、そのあとの期間で検証する方法。未来の情報が学習に入らない | [強いモデルと、正直な評価（勾配ブースティング・ハイパーパラメータ）](../advanced/14-aiml/01-boosting.md) |
| ☆ランダム探索 | 設定を、決めた範囲から乱数で選んで試す方法。格子（全部の組み合わせ）と比べられる | [強いモデルと、正直な評価（勾配ブースティング・ハイパーパラメータ）](../advanced/14-aiml/01-boosting.md) |
| <span class="term-star">★</span>シャッフルしたときの重要度 | 1つの列だけをシャッフルしたとき、外れがどれだけ増えるか。学習に使っていないデータで測る | [なぜその予測？（重要度・部分依存・シャープレイ値）](../advanced/14-aiml/02-explain.md) |
| <span class="term-star">★</span>部分依存 | 全部の行で1つの列だけをある値にしたときの、予測の平均。値を変えて線にする | [なぜその予測？（重要度・部分依存・シャープレイ値）](../advanced/14-aiml/02-explain.md) |
| ☆ICE | 部分依存を平均する前の、1行ごとの線 | [なぜその予測？（重要度・部分依存・シャープレイ値）](../advanced/14-aiml/02-explain.md) |
| <span class="term-star">★</span>シャープレイ値 | 1つの予測を、列ごとの寄与に分けた値。列を入れる順番すべてで、入れる前後の差を平均する | [なぜその予測？（重要度・部分依存・シャープレイ値）](../advanced/14-aiml/02-explain.md) |
| <span class="term-star">★</span>ニューロン | 入力に重みをかけて足し、活性化関数で曲げて出す、計算の単位 | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| <span class="term-star">★</span>活性化関数 | tanh・シグモイド・ReLUなど、値を曲げる関数。これがないと直線しか表せない | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| <span class="term-star">★</span>損失関数 | 予測と正解のずれを、1つの数で表す関数（このページでは交差エントロピー） | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| <span class="term-star">★</span>勾配降下法 | 勾配の逆向きへ、学習率の大きさだけ重みを動かすことをくり返す学習の方法 | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| <span class="term-star">★</span>誤差逆伝播（バックプロパゲーション） | 連鎖律を使い、出力側から入力側へ順に勾配を計算する方法 | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| ☆学習率 | 1回の更新で、重みをどれだけ動かすか | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| ☆勾配チェック | 逆伝播の勾配を、数値微分と比べて確かめること | [ニューラルネットを作る](../advanced/14-aiml/03-neural-net.md) |
| <span class="term-star">★</span>自動微分 | 計算を記録し、連鎖律で正確な勾配を自動で求める方法。数値微分（近似）とも、式を変形する微分とも違う | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| <span class="term-star">★</span>計算グラフ | 1つ1つの計算を節にし、材料と結果を矢印でつないだ図 | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| <span class="term-star">★</span>連鎖律 | 合成関数の微分は、それぞれの微分のかけ算。道が合流したら足す | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| <span class="term-star">★</span>トポロジカル順 | 矢印の元（材料）が、必ず先に来る並べ方 | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| ☆前向きモード・後ろ向きモード | 自動微分の2つのやり方。後ろ向き（リバース）モードが逆伝播 | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| ☆ガベージコレクション（GC） | 使われなくなったメモリを片付けるしくみ。Pythonでは、循環参照を探して片付ける | [自動微分を作る](../advanced/14-aiml/04-autodiff.md) |
| <span class="term-star">★</span>トークン | 言語モデルが読み書きする部品。番号で表す | [トークナイザを作る](../advanced/14-aiml/05-tokenizer.md) |
| <span class="term-star">★</span>トークナイザ | 文章をトークンの列にし、トークンの列を文章に戻す道具 | [トークナイザを作る](../advanced/14-aiml/05-tokenizer.md) |
| <span class="term-star">★</span>BPE（バイト対符号化） | よく隣り合う組を1つにまとめることをくり返して、語彙を作る方法 | [トークナイザを作る](../advanced/14-aiml/05-tokenizer.md) |
| <span class="term-star">★</span>語彙（ボキャブラリ） | トークナイザが知っているトークンの一覧。その数を語彙の大きさと呼ぶ | [トークナイザを作る](../advanced/14-aiml/05-tokenizer.md) |
| ☆事前分割 | まとめてはいけない切れ目で、先に文章を切っておくこと | [トークナイザを作る](../advanced/14-aiml/05-tokenizer.md) |
| <span class="term-star">★</span>埋め込み（エンベディング） | 番号（トークン・商品）ごとに持つ、数の並び。学習で決まる | [埋め込みと意味の距離](../advanced/14-aiml/06-embedding.md) |
| <span class="term-star">★</span>コサイン類似度 | 2つのベクトルの向きの近さ。−1〜1 | [埋め込みと意味の距離](../advanced/14-aiml/06-embedding.md) |
| <span class="term-star">★</span>分布仮説 | 周りに来るものが似ていれば、それ自体の意味も似ている、という考え方 | [埋め込みと意味の距離](../advanced/14-aiml/06-embedding.md) |
| ☆ネガティブサンプリング | 本物の組と、でたらめに選んだ組を見分けるように学ぶ方法 | [埋め込みと意味の距離](../advanced/14-aiml/06-embedding.md) |
| ☆主成分分析（PCA） | たくさんの次元のデータを、ばらつきの大きい向きに写して、少ない次元で眺める方法 | [埋め込みと意味の距離](../advanced/14-aiml/06-embedding.md) |
| <span class="term-star">★</span>Attention（注意） | Q と K の合い具合で重みを決め、V を混ぜるしくみ | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| <span class="term-star">★</span>Q・K・V | クエリ（探しているもの）・キー（見出し）・バリュー（中身） | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| <span class="term-star">★</span>softmax | 数の並びを、0〜1で合計1の重みにする関数 | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| <span class="term-star">★</span>因果マスク | 未来の位置を見ないように、重みを0にするしくみ | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| ☆マルチヘッド | いくつもの Attention を並べて、違う見方を同時に持つしくみ | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| ☆コンテキストウィンドウ | モデルが1回に読めるトークンの長さ | [Attentionを作る](../advanced/14-aiml/07-attention.md) |
| <span class="term-star">★</span>次トークン予測 | それまでのトークンから、次のトークンの確率を当てる問題。GPTの学習のすべて | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| <span class="term-star">★</span>過学習（覚えすぎ） | 学習データでは成績が上がるのに、学習に使っていないデータでは下がること | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| <span class="term-star">★</span>評価データ | 学習に使わず、成績を測るためだけに取っておくデータ | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| ☆残差の接続 | 層の入力を、層の出力にそのまま足すこと | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| ☆LayerNorm | ベクトルを平均0・分散1にそろえ、学習する倍率とずれを掛け足すこと | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| ☆Adam | 勾配の平均と大きさの平均を使って、パラメータごとに歩幅を変える更新方法 | [小さなGPTを学習させる](../advanced/14-aiml/08-tiny-gpt.md) |
| <span class="term-star">★</span>温度 | logits を割る数。低いほど決まった答え、高いほどばらばらな答えになる | [文の作り方を選ぶ（温度・top-k・top-p）](../advanced/14-aiml/09-sampling.md) |
| <span class="term-star">★</span>貪欲法 | いつも、いちばん確率の高いトークンを選ぶ方法。温度0にあたる | [文の作り方を選ぶ（温度・top-k・top-p）](../advanced/14-aiml/09-sampling.md) |
| ☆top-k | 確率の高い k 個だけから選ぶ方法 | [文の作り方を選ぶ（温度・top-k・top-p）](../advanced/14-aiml/09-sampling.md) |
| ☆top-p（nucleus） | 確率の高い順に足して p 以上になるまでのトークンだけから選ぶ方法 | [文の作り方を選ぶ（温度・top-k・top-p）](../advanced/14-aiml/09-sampling.md) |
| <span class="term-star">★</span>RAG | 質問に関係する資料を探して、AIへの指示に入れてから答えさせる方法 | [資料を探して答える（RAG）](../advanced/14-aiml/10-rag.md) |
| <span class="term-star">★</span>チャンク（切れ端） | 探しやすいように、資料を分けたひとかたまり | [資料を探して答える（RAG）](../advanced/14-aiml/10-rag.md) |
| <span class="term-star">★</span>recall@k | 探した結果の上位 `k` 件に、正解が入っていた質問の割合 | [資料を探して答える（RAG）](../advanced/14-aiml/10-rag.md) |
| ☆BM25 | 共通する言葉の数・めずらしさ・文の長さから点数を付ける、キーワード検索の方法 | [資料を探して答える（RAG）](../advanced/14-aiml/10-rag.md) |
| ☆ハイブリッド検索 | キーワード検索とベクトル検索を組み合わせる方法 | [資料を探して答える（RAG）](../advanced/14-aiml/10-rag.md) |
| <span class="term-star">★</span>評価セット | 質問と正解の組を集めたもの。版を変えるたびに、同じものでAIを測る | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| <span class="term-star">★</span>開発用と確かめ用 | 調整に使う質問（dev）と、最後に確かめる質問（test）。分けないと、良くなったように見えるだけのことがある | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| <span class="term-star">★</span>対応のある比較 | 同じ質問どうしで組にして、2つの版の結果を比べること | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| ☆LLMによる採点 | 決めた基準にしたがって、LLMに答えを採点させること。人の採点と合うか確かめてから使う | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| ☆プロンプトキャッシュ | 同じ書き出しの指示をくり返し送るとき、前の処理を使い回して、速く安くするしくみ | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| ☆バッチ処理 | たくさんの問い合わせをまとめて送り、あとで結果を受け取る方法 | [AIの答えを評価する（評価セット・キャッシュ・バッチ）](../advanced/14-aiml/11-eval.md) |
| <span class="term-star">★</span>拡散モデル | 雑音を当てる練習をして、雑音から少しずつ形を作る生成のモデル | [雑音から形を作る（拡散モデル）](../advanced/14-aiml/12-diffusion.md) |
| <span class="term-star">★</span>雑音の予定（スケジュール） | 時刻ごとに、どれだけ雑音を足すかの決まり | [雑音から形を作る（拡散モデル）](../advanced/14-aiml/12-diffusion.md) |
| ☆ガイダンス | ラベルありとなしの予測を混ぜて、ラベルの方へ強く押す方法 | [雑音から形を作る（拡散モデル）](../advanced/14-aiml/12-diffusion.md) |
| ☆潜在拡散 | 画像を小さな表現（潜在空間）に縮めてから、そこで拡散モデルを使う方法 | [雑音から形を作る（拡散モデル）](../advanced/14-aiml/12-diffusion.md) |
| <span class="term-star">★</span>微調整（ファインチューニング） | 学習ずみのモデルを出発点に、新しいデータで学習を続けて、目的に合わせること | [学習ずみのモデルを、お店に合わせる（微調整とLoRA）](../advanced/14-aiml/13-lora.md) |
| <span class="term-star">★</span>LoRA | 重みを固定し、細長い2枚の行列の積（低いランクの差分）だけを学ぶ微調整の方法 | [学習ずみのモデルを、お店に合わせる（微調整とLoRA）](../advanced/14-aiml/13-lora.md) |
| ☆破滅的忘却 | 新しいデータで学習すると、前に学んだことの成績が下がること | [学習ずみのモデルを、お店に合わせる（微調整とLoRA）](../advanced/14-aiml/13-lora.md) |
| ☆ランク | 行列が、いくつの独立した方向を持つか。LoRA の差分のランクは `r` 以下 | [学習ずみのモデルを、お店に合わせる（微調整とLoRA）](../advanced/14-aiml/13-lora.md) |

## 15 AI開発

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>tool_use・tool_result | モデルからの道具の頼みと、こちらからの結果。`id` で対応させる | [エージェントを作る（道具を使うループ）](../advanced/15-aidev/01-agent.md) |
| <span class="term-star">★</span>コンテキスト | モデルが一度に読む会話の全体。道具の結果もここに積み重なる | [エージェントを作る（道具を使うループ）](../advanced/15-aidev/01-agent.md) |
| ☆`stop_reason` | モデルが止まった理由。`tool_use` なら道具を待っている | [エージェントを作る（道具を使うループ）](../advanced/15-aidev/01-agent.md) |
| ☆まねのモデル | 決まった筋書きで答える、テスト用の偽物のモデル | [エージェントを作る（道具を使うループ）](../advanced/15-aidev/01-agent.md) |
| <span class="term-star">★</span>Hooks | Claude Code の決まった場面で、自分のコマンドを動かす仕組み | [Claude Codeを観察する（Hooksで道具の呼び出しを記録する）](../advanced/15-aidev/02-observe.md) |
| <span class="term-star">★</span>PreToolUse・PostToolUse | 道具の前と、成功のあとのイベント。前は止められ、あとは止められない | [Claude Codeを観察する（Hooksで道具の呼び出しを記録する）](../advanced/15-aidev/02-observe.md) |
| <span class="term-star">★</span>観察できること | 本人の説明ではなく、記録から何が起きたかを確かめられること | [Claude Codeを観察する（Hooksで道具の呼び出しを記録する）](../advanced/15-aidev/02-observe.md) |
| ☆`tool_use_id` | 1 回の道具の呼び出しの名前。前とあとの記録を組にする | [Claude Codeを観察する（Hooksで道具の呼び出しを記録する）](../advanced/15-aidev/02-observe.md) |
| ☆秘密の隠し方 | 記録に鍵やパスワードを残さないよう、`***` にすること | [Claude Codeを観察する（Hooksで道具の呼び出しを記録する）](../advanced/15-aidev/02-observe.md) |
| <span class="term-star">★</span>MCP サーバー | 道具やデータを、決まった形で AI のアプリに渡すプログラム | [MCPサーバーを作る（社内の在庫をAIに見せる）](../advanced/15-aidev/03-mcp.md) |
| <span class="term-star">★</span>`tools/list`・`tools/call` | 道具の一覧を聞く頼みと、道具を呼ぶ頼み | [MCPサーバーを作る（社内の在庫をAIに見せる）](../advanced/15-aidev/03-mcp.md) |
| <span class="term-star">★</span>`isError` | 道具が失敗したことを、結果の中で知らせる印 | [MCPサーバーを作る（社内の在庫をAIに見せる）](../advanced/15-aidev/03-mcp.md) |
| ☆`server/discover` | 2026-07-28 版で、サーバーの機能と対応する版を聞く頼み | [MCPサーバーを作る（社内の在庫をAIに見せる）](../advanced/15-aidev/03-mcp.md) |
| ☆cursor | 結果が多いときに、続きを取るための目印 | [MCPサーバーを作る（社内の在庫をAIに見せる）](../advanced/15-aidev/03-mcp.md) |
| <span class="term-star">★</span>権限の規則（deny・ask・allow） | 道具の呼び出しを、止める・聞く・許すに分ける表 | [ガードレールを設計する（AIが本番のDBを消しかけた）](../advanced/15-aidev/04-guard.md) |
| <span class="term-star">★</span>ガードレール | AI が危ない操作をしかけたときに止める仕組み。種類の違う守りを重ねる | [ガードレールを設計する（AIが本番のDBを消しかけた）](../advanced/15-aidev/04-guard.md) |
| ☆`permissionDecision` | PreToolUse の Hooks が返す決まり（allow・deny・ask など） | [ガードレールを設計する（AIが本番のDBを消しかけた）](../advanced/15-aidev/04-guard.md) |
| ☆フェイルオープン・フェイルクローズ | 守りが壊れたときに、通すか止めるか | [ガードレールを設計する（AIが本番のDBを消しかけた）](../advanced/15-aidev/04-guard.md) |
| <span class="term-star">★</span>Subagent | 自分のコンテキストで横道の仕事をし、要約だけを返す、別の AI の係 | [Subagentで分ける（大きな調べものを速く、確かに）](../advanced/15-aidev/05-subagent.md) |
| <span class="term-star">★</span>コンテキストの分離 | 読んだものを係の側に置き、メインの会話に積もらせないこと | [Subagentで分ける（大きな調べものを速く、確かに）](../advanced/15-aidev/05-subagent.md) |
| <span class="term-star">★</span>照合（クロスチェック） | 係の主張を、元の資料や別の係で確かめること | [Subagentで分ける（大きな調べものを速く、確かに）](../advanced/15-aidev/05-subagent.md) |
| ☆ファンアウト・ファンイン | 仕事を広げて並べ、結果を 1 つに集めること | [Subagentで分ける（大きな調べものを速く、確かに）](../advanced/15-aidev/05-subagent.md) |
| ☆`description` | Subagent をいつ使うかを、Claude に教える短い説明 | [Subagentで分ける（大きな調べものを速く、確かに）](../advanced/15-aidev/05-subagent.md) |
| <span class="term-star">★</span>設定の層 | managed・command line・local・project・user の 5 つ。上ほど強い | [チームに配る（全員の設定をそろえたい）](../advanced/15-aidev/06-team.md) |
| <span class="term-star">★</span>管理者の設定（managed settings） | 組織が配り、開発者が上書きできない設定 | [チームに配る（全員の設定をそろえたい）](../advanced/15-aidev/06-team.md) |
| <span class="term-star">★</span>Plugin | Skill・Subagent・Hooks・MCP サーバーなどを 1 つにまとめて配る形 | [チームに配る（全員の設定をそろえたい）](../advanced/15-aidev/06-team.md) |
| ☆マーケットプレイス | Plugin の一覧。チームはここから入れる | [チームに配る（全員の設定をそろえたい）](../advanced/15-aidev/06-team.md) |
| ☆`${CLAUDE_PLUGIN_ROOT}` | 入れた Plugin の場所を指す変数 | [チームに配る（全員の設定をそろえたい）](../advanced/15-aidev/06-team.md) |
| <span class="term-star">★</span>仕様からのテスト | コードではなく仕様（境目・順番・おかしな入力）を見て書くテスト | [AIの成果物を確かめる（テストに合格したのに、ポイントがずれた）](../advanced/15-aidev/07-verify.md) |
| <span class="term-star">★</span>pass@k | k 個の案を選んだとき、1 つでも正しいものが入る見込み | [AIの成果物を確かめる（テストに合格したのに、ポイントがずれた）](../advanced/15-aidev/07-verify.md) |
| ☆生き残った変異体 | 壊したのにテストが通ったもの。テストが確かめていない場所を示す | [AIの成果物を確かめる（テストに合格したのに、ポイントがずれた）](../advanced/15-aidev/07-verify.md) |
| ☆テストの写し | コードを読んで書いたために、コードの誤りまで正解にしてしまうテスト | [AIの成果物を確かめる（テストに合格したのに、ポイントがずれた）](../advanced/15-aidev/07-verify.md) |
| <span class="term-star">★</span>段階的な公開 | 一部の人から出し、問題がなければ広げる。悪ければ止める | [大きな機能をAIと進める（1か月かかる機能を、少しずつ出す）](../advanced/15-aidev/08-bigfeature.md) |
| ☆expand と contract | 新しい形を足してから移し、最後に古い形を消す、互換性を保つ変え方 | [大きな機能をAIと進める（1か月かかる機能を、少しずつ出す）](../advanced/15-aidev/08-bigfeature.md) |
| ☆ビッグバン | すべてを最後に一度でまとめて出すこと | [大きな機能をAIと進める（1か月かかる機能を、少しずつ出す）](../advanced/15-aidev/08-bigfeature.md) |

## 16 システム設計

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>テールレイテンシ | 遅いほうの端（p99 など）の遅さ。平均では見えない | [非機能要件を数字にする（「速くて落ちない」を決める）](../advanced/16-arch/01-nfr.md) |
| ☆ファンアウト | 1 つの頼みで、裏の部品をいくつも呼ぶこと。いちばん遅いものを待つ | [非機能要件を数字にする（「速くて落ちない」を決める）](../advanced/16-arch/01-nfr.md) |
| ☆概算（見積もり） | 前提を書き出し、桁が合う程度に計算すること。あとで記録と比べて直す | [非機能要件を数字にする（「速くて落ちない」を決める）](../advanced/16-arch/01-nfr.md) |
| <span class="term-star">★</span>thundering herd | 期限切れなどで、同じ読み込みが下の層に一度に押しよせること | [キャッシュの上級（キャッシュが切れた瞬間に落ちる）](../advanced/16-arch/02-cache.md) |
| <span class="term-star">★</span>request coalescing | 同じものへの同時の読み込みを、1 回にまとめること（single flight とも呼ぶ） | [キャッシュの上級（キャッシュが切れた瞬間に落ちる）](../advanced/16-arch/02-cache.md) |
| <span class="term-star">★</span>stale-while-revalidate | 古い値で答えながら、裏で 1 回だけ読み直すこと | [キャッシュの上級（キャッシュが切れた瞬間に落ちる）](../advanced/16-arch/02-cache.md) |
| ☆TTL のジッタ | 期限を少しずつ乱数でずらして、同時に切れないようにすること | [キャッシュの上級（キャッシュが切れた瞬間に落ちる）](../advanced/16-arch/02-cache.md) |
| ☆非同期の複製 | 主が「書けた」と返したあとで、複製に届く書き方。届く前に主が落ちると失われる | [キャッシュの上級（キャッシュが切れた瞬間に落ちる）](../advanced/16-arch/02-cache.md) |
| <span class="term-star">★</span>少なくとも 1 回の配信 | なくさない代わりに、2 回以上届くことを許す届け方（at-least-once） | [キューの上級（注文の順番が入れかわる）](../advanced/16-arch/03-queue.md) |
| <span class="term-star">★</span>冪等な受け手 | 同じメッセージを何度受け取っても、1 回分しか反映しない受け手 | [キューの上級（注文の順番が入れかわる）](../advanced/16-arch/03-queue.md) |
| <span class="term-star">★</span>DLQ | 何度やっても処理できないメッセージを移す、別のキュー（デッドレターキュー） | [キューの上級（注文の順番が入れかわる）](../advanced/16-arch/03-queue.md) |
| ☆見えない時間 | 受け取ったメッセージを、ほかの受け手から隠しておく時間（visibility timeout） | [キューの上級（注文の順番が入れかわる）](../advanced/16-arch/03-queue.md) |
| ☆ジッタ | 待ち時間に足す乱数。みんなの再試行の時刻をばらけさせる | [キューの上級（注文の順番が入れかわる）](../advanced/16-arch/03-queue.md) |
| <span class="term-star">★</span>Saga | 各サービスの小さなトランザクションを順に進め、失敗したら取り消しで戻す仕組み | [Saga（決済だけ成功した）](../advanced/16-arch/04-saga.md) |
| <span class="term-star">★</span>補償トランザクション | 終わった手順を打ち消す、反対の処理（返金・在庫を戻す・取り消し） | [Saga（決済だけ成功した）](../advanced/16-arch/04-saga.md) |
| <span class="term-star">★</span>オーケストレーション | 進め役が、どの手順をいつ行うかを指示する進め方 | [Saga（決済だけ成功した）](../advanced/16-arch/04-saga.md) |
| ☆コレオグラフィ | 各サービスが出来事を出し、それを見た次のサービスが動く進め方 | [Saga（決済だけ成功した）](../advanced/16-arch/04-saga.md) |
| <span class="term-star">★</span>ランポート時計 | 出来事ごとに 1 つ進め、受け取ったら「大きいほう ＋ 1」にする数。因果の順番を守る | [時計とCAP定理（2つの店で同時に最後の1個）](../advanced/16-arch/05-clock.md) |
| <span class="term-star">★</span>ベクトル時計 | 機械ごとの数を並べたもの。「前」「後」「同時」を見分けられる | [時計とCAP定理（2つの店で同時に最後の1個）](../advanced/16-arch/05-clock.md) |
| <span class="term-star">★</span>CAP 定理 | 分断が起きたとき、一貫性と可用性の両方は取れない、という考え | [時計とCAP定理（2つの店で同時に最後の1個）](../advanced/16-arch/05-clock.md) |
| ☆PACELC | 分断がないときも、速さと一貫性の取り引きがある、という考え | [時計とCAP定理（2つの店で同時に最後の1個）](../advanced/16-arch/05-clock.md) |
| ☆LWW | 最後に書いたものを残す（last write wins）。時計がずれると、新しい書きこみを捨てる | [時計とCAP定理（2つの店で同時に最後の1個）](../advanced/16-arch/05-clock.md) |
| <span class="term-star">★</span>合意（コンセンサス） | 複数の台が、落ちたり遅れたりしても、同じ答えに決まる仕組み | [Raftを作る（リーダーが落ちたら？）](../advanced/16-arch/06-raft.md) |
| <span class="term-star">★</span>term | 選挙ごとに 1 つ進む番号。古い term のリーダーの言うことは聞かない | [Raftを作る（リーダーが落ちたら？）](../advanced/16-arch/06-raft.md) |
| <span class="term-star">★</span>確定（commit） | 過半数に複製され、もう消えないと決まった項目 | [Raftを作る（リーダーが落ちたら？）](../advanced/16-arch/06-raft.md) |
| ☆AppendEntries | リーダーがログの続きを送る頼み。空のものは「生きている」合図（ハートビート） | [Raftを作る（リーダーが落ちたら？）](../advanced/16-arch/06-raft.md) |
| ☆RequestVote | 候補が票を頼む頼み。自分のログの最後の term と長さを付ける | [Raftを作る（リーダーが落ちたら？）](../advanced/16-arch/06-raft.md) |
| <span class="term-star">★</span>レート制限 | 決まった時間に通す頼みの数に、上限を付けること | [レート制限とバックプレッシャー（1つのアプリが全部を止めた）](../advanced/16-arch/07-ratelimit.md) |
| <span class="term-star">★</span>トークンバケット | 一定の速さでトークンがたまり、上限まで貯められるバケツ。少しの集中（burst）は許し、平均は rate に抑える | [レート制限とバックプレッシャー（1つのアプリが全部を止めた）](../advanced/16-arch/07-ratelimit.md) |
| <span class="term-star">★</span>バックプレッシャー | 受け手があふれそうなとき、送り手に「遅くして」と伝え返すこと | [レート制限とバックプレッシャー（1つのアプリが全部を止めた）](../advanced/16-arch/07-ratelimit.md) |
| ☆ロードシェディング | 処理しきれない頼みを、早めに断って捨てること | [レート制限とバックプレッシャー（1つのアプリが全部を止めた）](../advanced/16-arch/07-ratelimit.md) |
| ☆Retry-After | 「何秒後にもう一度」と伝える HTTP のヘッダー | [レート制限とバックプレッシャー（1つのアプリが全部を止めた）](../advanced/16-arch/07-ratelimit.md) |
| <span class="term-star">★</span>シャーディング | データを、キーで複数の台に分けて持つこと。1 つ 1 つをシャードと呼ぶ | [シャーディングと一貫性ハッシュ（1台に入りきらない）](../advanced/16-arch/08-shard.md) |
| <span class="term-star">★</span>一貫性ハッシュ | 台とキーを同じ輪の上に置き、時計回りで最初の台に割り当てる。台を足しても少しだけ動く | [シャーディングと一貫性ハッシュ（1台に入りきらない）](../advanced/16-arch/08-shard.md) |
| <span class="term-star">★</span>仮想ノード | 1 台に輪の上の点をたくさん持たせ、受け持ちをそろえる工夫 | [シャーディングと一貫性ハッシュ（1台に入りきらない）](../advanced/16-arch/08-shard.md) |
| ☆リバランス | 台の増減に合わせて、データを台の間で動かすこと | [シャーディングと一貫性ハッシュ（1台に入りきらない）](../advanced/16-arch/08-shard.md) |
| <span class="term-star">★</span>ADR | 設計の判断の記録。背景・検討した案・決定・結果・状態を書く | [設計を比べて選ぶ（どの案にする？）](../advanced/16-arch/09-design.md) |
| <span class="term-star">★</span>評価の表（決定行列） | 案ごとに、基準ごとの点と重みをかけて足し、比べる表 | [設計を比べて選ぶ（どの案にする？）](../advanced/16-arch/09-design.md) |
| <span class="term-star">★</span>感度分析 | 重みや見積もりを変えたとき、結論が変わるかを確かめること | [設計を比べて選ぶ（どの案にする？）](../advanced/16-arch/09-design.md) |
| ☆必須の要件 | 1 つでも満たさなければ、点に関係なく選べない条件 | [設計を比べて選ぶ（どの案にする？）](../advanced/16-arch/09-design.md) |
| ☆置きかえ（supersede） | 古い判断を、新しい判断で置きかえること。古い記録は残す | [設計を比べて選ぶ（どの案にする？）](../advanced/16-arch/09-design.md) |

## 17 総合プロジェクト

| 用語 | 意味 | 学ぶページ |
|---|---|---|
| <span class="term-star">★</span>OpenAPI | HTTP の API の仕様を、JSON か YAML で書く決まり。道具が読める | [要件と設計（こもれびの日に向けて）](../advanced/17-cap/01-design.md) |
| <span class="term-star">★</span>Idempotency-Key | 同じ注文の送り直しを見分けるために、アプリが付けるヘッダー | [要件と設計（こもれびの日に向けて）](../advanced/17-cap/01-design.md) |
| <span class="term-star">★</span>見積もりの幅 | 前提を変えたときに答えが動く範囲。1 つの数だけで決めない | [要件と設計（こもれびの日に向けて）](../advanced/17-cap/01-design.md) |
| ☆受け入れ条件 | 「これを満たせば完成」と合意した条件。仕様やテストにする | [要件と設計（こもれびの日に向けて）](../advanced/17-cap/01-design.md) |
| ☆契約（コントラクト） | API の仕様を、作る側と使う側の約束として扱うこと | [要件と設計（こもれびの日に向けて）](../advanced/17-cap/01-design.md) |
| <span class="term-star">★</span>条件付きの UPDATE | `WHERE qty >= ?` のように、条件を満たすときだけ書きかえる。変わった行の数で成否が分かる | [注文の基盤を作る（最後の10袋に50人）](../advanced/17-cap/02-orders.md) |
| <span class="term-star">★</span>outbox | 送るイベントを、データと同じトランザクションで DB に書いておく表 | [注文の基盤を作る（最後の10袋に50人）](../advanced/17-cap/02-orders.md) |
| <span class="term-star">★</span>契約テスト | 動いている API が、仕様どおりの状態コードと形で答えるかを確かめるテスト | [注文の基盤を作る（最後の10袋に50人）](../advanced/17-cap/02-orders.md) |
| ☆競合状態（レースコンディション） | 処理の順番しだいで、結果が変わってしまうこと | [注文の基盤を作る（最後の10袋に50人）](../advanced/17-cap/02-orders.md) |
| ☆SQLITE_BUSY | ほかの接続が書きこみ中で、待っても書けなかったときの SQLite の失敗 | [注文の基盤を作る（最後の10袋に50人）](../advanced/17-cap/02-orders.md) |
| <span class="term-star">★</span>出すはずだった時刻 | 開いた型の試験で、i 番目の頼みを出す予定の時刻。遅さはここから測る | [測って直す（遅さを正しく測る）](../advanced/17-cap/03-perf.md) |
| <span class="term-star">★</span>ロックの外で待つ | 外のサービスを呼ぶ間は、DB のロックを持たない | [測って直す（遅さを正しく測る）](../advanced/17-cap/03-perf.md) |
| ☆詰まり始め（ひざ） | 件数を上げていくと、p99 が急に伸び始める点 | [測って直す（遅さを正しく測る）](../advanced/17-cap/03-perf.md) |
| ☆確保と取り消し（authorize・void） | 決済で、まず金額を押さえ、注文にならなければ押さえを外す | [測って直す（遅さを正しく測る）](../advanced/17-cap/03-perf.md) |
| <span class="term-star">★</span>送り直しの嵐（リトライストーム） | 失敗した頼みが一斉に送り直され、相手が戻れなくなること | [壊して確かめる（決済が落ちた3秒間）](../advanced/17-cap/04-chaos.md) |
| <span class="term-star">★</span>少なくとも 1 回届ける（at-least-once） | 落ちても送り直すので、消えない代わりに 2 回届くことがある | [壊して確かめる（決済が落ちた3秒間）](../advanced/17-cap/04-chaos.md) |
| ☆準安定な障害 | きっかけがなくなっても、送り直しなどの負荷で落ちたままになる状態 | [壊して確かめる（決済が落ちた3秒間）](../advanced/17-cap/04-chaos.md) |
| <span class="term-star">★</span>BOLA（オブジェクト単位の認可の不備） | ID を変えるだけで、他人の記録を読んだり変えたりできる弱点 | [守る（他人のポイントが見える）](../advanced/17-cap/05-guard.md) |
| <span class="term-star">★</span>Mass Assignment | 送られた項目を、そのまま記録の項目に書きこんでしまう弱点 | [守る（他人のポイントが見える）](../advanced/17-cap/05-guard.md) |
| <span class="term-star">★</span>パストラバーサル | ファイル名に「../」を入れて、置き場所の外を読む攻撃 | [守る（他人のポイントが見える）](../advanced/17-cap/05-guard.md) |
| ☆監査の記録 | 誰が・いつ・何をしたかを残す記録。否認への備え | [守る（他人のポイントが見える）](../advanced/17-cap/05-guard.md) |
| ☆攻めのテスト | 攻め方をテストにして、直したあとも毎回動かすこと | [守る（他人のポイントが見える）](../advanced/17-cap/05-guard.md) |
| <span class="term-star">★</span>間接のプロンプトインジェクション | 資料や Web ページなど、AI が読む外の内容にまぎれた指示 | [AIの機能を足す（よくある質問に答える）](../advanced/17-cap/06-ai.md) |
| <span class="term-star">★</span>recall@k・MRR | 正しい資料が上位 k 個に入った割合・正しい資料の順位の逆数の平均 | [AIの機能を足す（よくある質問に答える）](../advanced/17-cap/06-ai.md) |
| <span class="term-star">★</span>答えの確かめ | LLM の答えを、決まったコードで調べてから返すこと（出典・許した値だけか） | [AIの機能を足す（よくある質問に答える）](../advanced/17-cap/06-ai.md) |
| ☆しきい値 | これより似ていなければ「わかりません」と答える境目 | [AIの機能を足す（よくある質問に答える）](../advanced/17-cap/06-ai.md) |
| ☆守りの重ね | 1 つの守りが破られても、次で止まるように重ねること | [AIの機能を足す（よくある質問に答える）](../advanced/17-cap/06-ai.md) |
| <span class="term-star">★</span>出す前の審査（PRR） | 本番に出す前に、約束を守れる証拠を 1 つずつ確かめること | [届けて運用する（出す前の審査と、その日の振り返り）](../advanced/17-cap/07-ops.md) |
| <span class="term-star">★</span>証拠がない | 確かめていないこと。合格ではない | [届けて運用する（出す前の審査と、その日の振り返り）](../advanced/17-cap/07-ops.md) |
| ☆催しの日の SLO | その日 1 日を期間として数える SLO | [届けて運用する（出す前の審査と、その日の振り返り）](../advanced/17-cap/07-ops.md) |
| ☆ゆっくり燃える | バーンレートは低いが、長く続いて予算を使い切ること | [届けて運用する（出す前の審査と、その日の振り返り）](../advanced/17-cap/07-ops.md) |
