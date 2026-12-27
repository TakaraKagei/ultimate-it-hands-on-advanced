---
id: A01-OS-005
title: 権限の細かい設計（共有フォルダの事故を防ぐ）
level: 上級
area: OSとLinux
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-27
versions:
  python: "3.14"
  docker: "29"
  sudo: "1.9.16"
sources:
  - title: "Linux man-pages：acl(5)"
    url: "https://man7.org/linux/man-pages/man5/acl.5.html"
  - title: "Linux man-pages：inode(7)（setgid・sticky のフォルダ）"
    url: "https://man7.org/linux/man-pages/man7/inode.7.html"
  - title: "Linux カーネル：/proc/sys/fs（protected_regular）"
    url: "https://www.kernel.org/doc/html/latest/admin-guide/sysctl/fs.html"
  - title: "sudoers manual"
    url: "https://www.sudo.ws/docs/man/sudoers.man/"
  - title: "visudo manual"
    url: "https://www.sudo.ws/docs/man/visudo.man/"
---

# 権限の細かい設計（共有フォルダの事故を防ぐ）

## このページでできるようになること

- モード・setgid・sticky・ACL を組み合わせて、共有フォルダの「読めない」「消された」を防ぐ設計ができる
- Linux が権限を判定する順番を自分で作り、本物の判定と比べて説明できる
- sudo を「全部」ではなく役割ごとに分け、抜け道（シェルへの脱出・`*`・書けるスクリプト）を見つけられる

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `02-os/05-perms/lab/Dockerfile` | 最初からある。ACL と sudo が使える実験室（`uitho-perms`）。利用者 suzuki・yamada（data）、tanaka（store）、kuroda |
| `02-os/05-perms/tools/compare_perms.py` | 最初からある。本物の Linux の判定と、自分の `perms.py` の判定を比べる |
| `02-os/05-perms/tools/compare_sudo.py` | 最初からある。本物の sudo の判定と、自分の `sudoers.py` の判定を比べる |
| `02-os/05-perms/review/yamada_shared_plan.md`・`yamada_sudoers` | 最初からある。山田さんの案（`A01-OS-005-R1`で調べる） |
| `02-os/05-perms/perms.py` | 自分で作る（`A01-OS-005-H1`） |
| `02-os/05-perms/sudoers.py` | 自分で作る（`A01-OS-005-H2`） |

前のレッスン（`A01-OS-004`）で、毎晩の仕事を root でない利用者で動かしました。このレッスンでは、人が使う共有フォルダと、root の力を分ける決まりを設計します。

## 案件の場面

!!! case "相談　共有フォルダの事故が続いた"

    **鈴木さん（データ）より：**
    私が作ったレポートを、山田さんが書きかえられませんでした。店長の田中さんにも読んでほしいのですが、読めません。

    **田中さん（店長）より：**
    ほかの人のファイルを、うっかり消してしまいました。消せるとは思いませんでした。

    **山田さんより：**
    全部 777 にして、sudo は自分に全部付ければ、もう困りません（`review/yamada_shared_plan.md`）。

    **黒田さん（DB）より：**
    それでは事故が「起きない」のではなく「誰でも起こせる」になります。必要な人に、必要な分だけ渡しましょう。

## まずイメージをつかもう

!!! analogy "例えると"

    事務所の共有の棚です。

    - 引き出しごとに、持ち主・係・それ以外の人の 3 種類の鍵がある（モード）
    - 特定の人にだけ、別の鍵を渡せる（ACL）。でも、棚には「合鍵の上限」がある（mask）
    - 棚に入れた書類は、棚の係の色に自動で変わる（setgid）
    - 「自分の書類だけ取り出せる」錠を付けられる（sticky）
    - 管理人には、何でも開くマスターキーではなく、「この 2 つの仕事だけ」のカードを渡す（sudo の役割）

    **例えが合わないところ：** 本物の棚では、鍵を 2 本持っていれば両方試せます。Linux は、当てはまった最初の 1 つだけで決め、ほかは試しません。

![引き出しの多い共有の棚の前で、人々が形の違う鍵を持つ。3人は真ん中の大きな引き出しの鍵をそろって持ち、横の錠付きの引き出しの前には管理人が立つ](img/perms.webp)
<p class="fig-caption">必要な人に、必要な分だけ。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| モード | 持ち主・グループ・その他に、読む（r=4）・書く（w=2）・実行（x=1）。`chmod 640` |
| フォルダの `r`・`w`・`x` | `r` は名前の一覧、`w` は作る・消す・名前を変える、`x` は中に入る（通る） |
| umask | 新しく作るときに外す許可。022 なら、グループとその他の w を外す |
| グループ | 利用者の集まり。`id -Gn` で自分のグループを見る |
| sudo | 決まり（sudoers）に従って、ほかの利用者（多くは root）として命令を動かす |

### 共有フォルダの道具

| 道具 | 公式の説明より |
|---|---|
| setgid のフォルダ（`chmod 2770`） | 中に作ったファイルは、フォルダのグループを引きつぐ。中に作ったフォルダも setgid になる |
| sticky のフォルダ（`chmod 3770` の 1） | 中のファイルの名前を変えたり消したりできるのは、ファイルの持ち主・フォルダの持ち主・特権のあるプロセスだけ |
| ACL（`setfacl -m u:tanaka:r-x`） | 持ち主・名前付きの利用者・グループ・その他の順に判定する。グループに当たって許可がなければ、その他には進まず断る |
| mask | 名前付きの利用者・名前付きのグループ・持ち主のグループに渡せる許可の上限 |
| 既定の ACL（`setfacl -m d:…`） | フォルダに付けると、中に新しく作ったものが、それを自分の ACL として引きつぐ |

### sudo の決まり（sudoers）

| 書き方 | 公式の説明より |
|---|---|
| `/usr/bin/id`（引数なし） | どんな引数でも動かせる |
| `/usr/local/sbin/uitho-backup ""` | 引数なしでだけ動かせる |
| `*`（引数の中） | 空白もふくめて何にでも合う。公式も「注意して使う」としている |
| 複数の行が当てはまる | 最後に当てはまった行を使う（いちばん細かい行とは限らない） |
| `sudoedit /etc/uitho/nightly.conf` | ファイルを編集させる。実験では、編集の道具は root ではなく、頼んだ人として動いた |
| `visudo` | 書いたものを、置く前に書き方の誤りを調べる |

!!! question "考えてみよう　`A01-OS-005-Q1`"

    - `menu.txt` はモード `604`、グループ store です。店長の田中さん（store）と、黒田さん（どのグループでもない）は、それぞれ読めますか。
    - 共有フォルダを `777` にすると、鈴木さんの「書けない」と、田中さんの「消せてしまった」は、それぞれどうなりますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>ACL と mask | 特定の利用者・グループに許可を足す仕組み。mask が、その上限になる |
| <span class="term-star">★</span>setgid と sticky | フォルダのグループを引きつがせる印。自分のファイルだけ消せるようにする印 |
| <span class="term-star">★</span>最小の権限 | 仕事に必要な分だけを渡すこと。sudo は役割ごとに、命令を決めて渡す |
| ☆既定の ACL | フォルダに付ける ACL。中に新しく作ったものに引きつがれる |
| ☆シェルへの脱出 | less・vi・find など、許された道具から別の命令を動かし、root の力を使うこと |
| ☆sudoedit | ファイルの編集だけを、root の力で安全に許す仕組み |

## 実験室を用意しよう

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
docker build -t uitho-perms 02-os/05-perms/lab
```

実験室の `systemctl` と `journalctl` は、sudo の判定を試すための、何もしない代わりのものです。

## 自分で作ろう　`A01-OS-005-H1`

**作るファイル：** `02-os/05-perms/perms.py`（作業フォルダ`1-workspace`の中。標準ライブラリだけ）

<!-- design:02-os/05-perms/perms.py -->
| 作るもの | すること |
|---|---|
| `parse_perm("r-x")`・`fmt_perm(5)` | 5 と `r-x` を行き来する |
| `Node`（dataclass） | owner・group・user_obj・group_obj・other・named_users・named_groups・mask・setgid・sticky・is_dir・default |
| `from_getfacl(text, is_dir)` | `getfacl -p` の出力から Node を作る。`# flags: -s-`・`default:`・`#effective:` に対応 |
| `access(node, user, groups, want)` | 持ち主→名前付きの利用者→グループ→その他の順に 1 つだけ当てはめる |
| `can_delete(dir, node, user, groups)` | フォルダに w と x。sticky なら、持ち主かフォルダの持ち主だけ |
| `create(dir, user, primary_group, umask, is_dir=False)` | setgid ならフォルダのグループ。既定の ACL があれば、umask ではなく既定の ACL を使う |
<!-- /design -->

```bash
python check.py A01-OS-005-H1
docker run --rm -v "$PWD/02-os/05-perms:/work" uitho-perms python3 /work/tools/compare_perms.py
```

## 自分で作ろう　`A01-OS-005-H2`

**作るファイル：** `02-os/05-perms/sudoers.py`（標準ライブラリだけ）

<!-- design:02-os/05-perms/sudoers.py -->
| 作るもの | すること |
|---|---|
| `parse(text)` | `Rule(line, who, runas, nopasswd, command)` のリスト。`Cmnd_Alias` を展開する。`(…)` がなければ root |
| `command_matches(pattern, command)` | `ALL`・引数なし・`""`・`*`（空白にも合う）の決まりで比べる |
| `allowed(rules, user, groups, command, runas="root")` | 最後に当てはまった行で、(できるか, パスワードなしか) |
| `audit(text)` | `(行, コード)`：`nopasswd-all`・`all-commands`・`shell-escape`・`wildcard-args`・`writable-path`・`relative-path` |
| `render(roles)` | `{役割: [命令]}` から `Cmnd_Alias` と `%役割 ALL=(root) …` を作る |
<!-- /design -->

```bash
python check.py A01-OS-005-H2
docker run --rm -v "$PWD/02-os/05-perms:/work" uitho-perms python3 /work/tools/compare_sudo.py
```

## 測ってみよう

`compare_perms.py` では 24 問、`compare_sudo.py` では 2 つの決まりで 12 問ずつ、自分の判定が本物と一致しました。

![持ち主、名前付きの利用者、グループ、otherの順に1つだけ当てはめる。グループに当たって許可がなければ、otherには進まず断る](img/perms-order.svg)
<p class="fig-caption">当てはまった最初の 1 つで決まる。グループに当たると、other には戻らない。</p>

- `menu.txt`（`604`・store）は、田中さんは読めず、黒田さんは読めた。グループに当たると、other の許可は使われない
- 田中さんに `rw-` を付けても、mask を `r--` にすると、読めるが書けなかった

![ふつうのフォルダではグループが作った人のものになり、setgidならフォルダのグループを引きつぐ。既定のACLがあるとumaskは使われず、田中さんの許可も付く](img/perms-create.svg)
<p class="fig-caption">「書けない」は、作ったときのグループと許可で決まっていた。</p>

- ふつうの `770` のフォルダでは、鈴木さんのファイルのグループは suzuki になり、山田さんは書けなかった。これが鈴木さんの事故の原因
- setgid にすると、グループが data になり、umask 002 で山田さんも書けた
- フォルダに ACL で田中さんを足しても、新しいファイルには付かず、田中さんは読めなかった。既定の ACL を付けると、umask 077 でも田中さんが読めた
- sticky にすると、山田さんは鈴木さんのファイルを消せず、鈴木さんは消せた。これで田中さんの事故を防げる
- おまけ：sticky のフォルダで、山田さんが鈴木さんのファイルに `>>` で書き足すと、モードでは書けるのに断られた。カーネルの `fs.protected_regular` が 2 で、グループが書ける sticky のフォルダでも、ファイルを作るかもしれない開き方を止めるため

![山田さんの案では、別のサービスの再起動やshadowの閲覧やbashまで許される。役割ごとの決まりでは、決めた1つの命令だけが許される](img/perms-sudo.svg)
<p class="fig-caption">「ログを読むだけ」「集計を動かし直すだけ」のつもりが、root の力になっていた。</p>

- 山田さんの案で、データの係の鈴木さんは、パスワードなしの `sudo find /etc -maxdepth 0 -exec id -u \;` で、root（0）として命令を動かせた
- `less /var/log/*` は `less /var/log/../../etc/shadow` にも当てはまった。`systemctl * nightly*` は `restart nightly.service ssh.service` にも当てはまった
- 店の係が書ける `backup.sh` を root で動かせるので、中身を書きかえれば root で何でもできる
- 役割ごとの決まりでは、`systemctl restart nightly.service` だけが許され、`--now` を足しただけでも断られた

!!! question "考えてみよう　`A01-OS-005-Q2`"

    - データの係に、設定ファイル `/etc/uitho/nightly.conf` を直させたいとき、`sudo vim /etc/uitho/nightly.conf` を許すのと、`sudoedit` を許すのでは、何が違いますか。
    - 決まりを `/etc/sudoers` に直接書いて、書き方を誤ると、何が起きますか。

!!! info "現場では"

    共有フォルダは「グループ＋setgid＋既定の ACL＋必要なら sticky」で設計し、777 は使いません。
    sudo は人ではなく役割（グループ）に渡し、命令と引数を決めます。`/etc/sudoers.d/` に分けて置き、`visudo -cf` で確かめてから入れます。

## AIの仕事を確かめよう

```text
共有フォルダで、チームのみんなが読み書きできるようにしてください。
```

| 確かめること | どう確かめるか |
|---|---|
| 777 にしていないか | グループと setgid で解いているか |
| 新しいファイル | 既定の ACL か umask で、あとから作ったファイルにも効くか |
| 消す権限 | 必要なら sticky を付けたか |
| sudo の範囲 | `ALL` や `NOPASSWD: ALL`、シェルへ抜けられる道具、引数の `*` がないか |
| 確かめた跡 | `getfacl`・`sudo -l -U`・`visudo -cf` で確かめたか |

## レビューしよう　`A01-OS-005-R1`

山田さんの案：`02-os/05-perms/review/yamada_shared_plan.md` と `yamada_sudoers`

- 9 つの項目のそれぞれで、何が問題かを、自分の `perms.py`・`sudoers.py` と、実験室の結果で説明してください。
- 直した設計（フォルダの作り方と sudoers）を書いてください。

## Claudeと答え合わせしよう

```text
A01-OS-005-Q1
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - Linux は、持ち主→名前付きの利用者→グループ→その他の順に、当てはまった 1 つだけで決める
    - 共有フォルダは、グループ＋setgid＋既定の ACL。消す事故は sticky で防ぐ。777 にしない
    - mask は ACL の上限。付けたはずの許可が効かないときは mask を見る
    - sudo は役割ごとに、命令と引数を決めて渡す。シェルへ抜けられる道具・`*`・書けるスクリプトを渡さない
    - 編集は `sudoedit`、決まりは `visudo -cf` で確かめてから置く

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| ACL を付けたのに新しいファイルで効かない | 既定の ACL（`d:`）も付けたか |
| 付けた許可が `#effective` で削られる | mask を見たか |
| グループの人が読めない | 作ったファイルのグループ（setgid か）と umask を見たか |
| sudo の判定が本物と合わない | 最後に当てはまった行を使っているか。`*` が空白にも合うようにしたか |
| sudo で「command not found」のように断られる | 決まりに書いた命令が、その場所に本当にあるか |

!!! next "次のレベル"

    次の `A01-OS-006`（任意）では、大量の JSON のログを、シェルの道具（jq・xargs）と Python で調べ、どこで Python に移すかを判断します。
