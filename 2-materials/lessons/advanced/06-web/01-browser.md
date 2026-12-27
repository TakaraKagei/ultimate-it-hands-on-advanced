---
id: A01-WEB-001
title: ブラウザの中で起きること（表示の速さとCore Web Vitals）
level: 上級
area: Web
required: true
time_min: 120
cost: 無料
env: [macOS, Linux, WSL2]
checked: 2026-12-25
versions:
  python: "3.14"
  docker: "29"
sources:
  - title: "web.dev：Web Vitals"
    url: "https://web.dev/articles/vitals"
  - title: "web.dev：Cumulative Layout Shift (CLS)"
    url: "https://web.dev/articles/cls"
  - title: "web.dev：Largest Contentful Paint (LCP)"
    url: "https://web.dev/articles/lcp"
  - title: "web.dev：Optimize Largest Contentful Paint"
    url: "https://web.dev/articles/optimize-lcp"
  - title: "web.dev：Interaction to Next Paint (INP)"
    url: "https://web.dev/articles/inp"
  - title: "MDN：Critical rendering path"
    url: "https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Critical_rendering_path"
  - title: "MDN：script 要素"
    url: "https://developer.mozilla.org/en-US/docs/Web/HTML/Element/script"
---

# ブラウザの中で起きること（表示の速さとCore Web Vitals）

## このページでできるようになること

- HTML・CSS・script・画像が、画面を描くまでの順番にどう効くかを説明できる
- LCP・INP・CLS を、自分のブラウザで測り、決まりどおりに計算できる
- 利用者から集めた値を、75パーセンタイルと端末の種類で正しく読める

## このレッスンで使うファイル

| ファイル・フォルダ | 使い方 |
|---|---|
| `06-web/01-browser/tools/site.py` | 最初からある。遅さや作りを URL で変えられる、練習用のメニューのページ |
| `06-web/01-browser/review/` | 最初からある（`A01-WEB-001-R1`で調べる） |
| `06-web/01-browser/cls.py` | 自分で作る（`A01-WEB-001-H1`） |
| `06-web/01-browser/waterfall.py` | 自分で作る（`A01-WEB-001-H2`） |

## 案件の場面

!!! case "相談　スマホでメニューが遅い"

    **北村CTOより：**
    「スマホでメニューを開くと、なかなか出ない」「押そうとしたら、ボタンがずれた」という声が届いています。

    **山田さんより：**
    自分の Mac で測ったら速かったので、問題ないと思います。報告をまとめました。

## まずイメージをつかもう

!!! analogy "例えると"

    ページの表示は、舞台の幕開けに似ています。

    - 台本（HTML）と、衣装や背景の指示（CSS）がそろうまで、幕は開かない
    - 属性なしの script は、「この人が来るまで準備を止めて」という係。来るまで、ほかの準備が進まない
    - 額縁（大きな写真）が遅れて届くと、客は主役の見せ場を待たされる（LCP）
    - あとから明かりを置いて、いすを押しのけると、客の目の前で物がずれる（CLS）

    **例えが合わないところ：** 本物の舞台は1回だけですが、ページは利用者ごとに、端末も回線も違います。だから、自分の画面で1回測っただけでは分かりません。

![舞台の上で、係の人たちが背景の幕を運び、机を置き、明かりを立てている。額縁はまだ空で、いすが傾いている。客席では、客が飲み物を飲みながら待っている](img/browser.webp)
<p class="fig-caption">準備がそろうまで幕は開かず、あとから置いた物は、ほかの物をずらす。<span class="ai-made">画像生成AIで作成</span></p>

## 仕組みを知ろう

### まず基礎のおさらい

| 基礎 | 中身 |
|---|---|
| HTML と DOM | ブラウザは HTML を読んで、部品の木（DOM）を作る |
| CSS | 見た目の決まり。全部読むまで、ブラウザは画面を描かない |
| script | JavaScript のプログラム。ふつうの `<script>` は、読み終えて動くまで HTML の解析を止める |
| 読みこみの順番 | 1 つのページで、HTML・CSS・画像・script を順に取ってくる |
| パーセンタイル | 値を小さい順に並べ、下から何 % の位置か。75 パーセンタイルは、4 人のうち 3 人がそれより速い値 |

### 描画までの道のり

![HTMLからDOM、CSSからCSSOMを作り、合わせたレンダーツリーからレイアウトとペイントへ進む流れと、属性なしのscriptがHTMLの読みこみを止め、CSSが描画を止めることを示す図](img/browser-pipeline.svg)
<p class="fig-caption">CSS は描画を止め、属性なしの script は HTML を読むのを止める。</p>

| 決まり | 中身（MDN） |
|---|---|
| CSS | 描画を止める。ブラウザは、CSS を全部受け取って処理するまで、ページを描かない |
| 属性なしの script | 取ってきて実行してから、HTML の続きを読む |
| `defer` | HTML を読み終えたあと、文書の順に実行する |
| `async` | 取ってくるあいだも HTML を読み続け、届いたらすぐ実行する。順番は決まらない |

### Core Web Vitals

| 指標 | 何を測るか | 「良い」の目安（web.dev） |
|---|---|---|
| LCP | いちばん大きい画像や文字のかたまりが描かれた時刻 | 2.5秒以下 |
| INP | クリック・タップ・キー操作のあと、次に画面が描かれるまで。いちばん長いもの（50回ごとに、いちばん長い1回を除く） | 200ミリ秒以下（500ミリ秒を超えると悪い） |
| CLS | 思いがけないレイアウトのずれの、いちばん大きいまとまり | 0.1以下 |

- web.dev は、ページを開いた回の75パーセンタイルで、スマホとパソコンを分けて見ることを勧めています
- LCP は、利用者が操作（タップ・スクロール・キー）すると、それより後の候補を出さなくなります
- LCP の時間は4つに分けて考えます（TTFB／読み込みを始めるまでの待ち／読み込み／描画の待ち）

### レイアウトのずれ

![要素が25%下へずれる例で、0.75と0.25をかけて0.1875になる。ブラウザで測った2つのずれは1秒未満の間なので1つのまとまりになり、CLSは0.250](img/browser-cls.svg)
<p class="fig-caption">1回のずれの値は「範囲の割合 × 距離の割合」。近いずれはまとめて足す。</p>

| 決まり（web.dev） | 中身 |
|---|---|
| ずれた要素 | 表示の中で、始まりの位置が変わった要素。足されただけ・大きさが変わっただけでは数えない（ほかを動かさなければ） |
| 範囲の割合 | ずれた要素の、前と後の表示の中の部分を合わせた面積 ÷ 表示の面積 |
| 距離の割合 | ずれた要素が横か縦に動いた、いちばん長い距離 ÷ 表示の長いほうの辺 |
| まとまり | ずれとずれの間が1秒未満で、全体が5秒までのものを1つのまとまりにする。CLS は、合計がいちばん大きいまとまり |
| 操作の直後 | 操作から500ミリ秒以内のずれは、除いてよい（`hadRecentInput`） |

!!! question "考えてみよう　`A01-WEB-001-Q1`"

    - 写真に `width` と `height` を書かないと、なぜ文字がずれるのでしょうか。描画までの道のりを使って説明してください。
    - script を head に属性なしで置くのと、`defer` を付けるのとでは、何が変わりますか。

### 覚えておく言葉

| 用語 | 意味 |
|---|---|
| <span class="term-star">★</span>LCP（Largest Contentful Paint） | いちばん大きい画像や文字のかたまりが描かれた時刻 |
| <span class="term-star">★</span>INP（Interaction to Next Paint） | 操作のあと、次に画面が描かれるまでの時間 |
| <span class="term-star">★</span>CLS（Cumulative Layout Shift） | 思いがけないレイアウトのずれの、いちばん大きいまとまりの合計 |
| <span class="term-star">★</span>描画を止める（render-blocking） | それがそろうまで、ブラウザが画面を描かないこと |
| ☆75パーセンタイル | 小さい順に並べて、4分の3のところの値 |
| ☆ラボのデータ・フィールドのデータ | 決まった環境で測った値 / 利用者のブラウザで集めた値 |

## 自分で作ろう　`A01-WEB-001-H1`

**作るファイル：** `06-web/01-browser/cls.py`（作業フォルダ`1-workspace`の中）。四角は `(x, y, 幅, 高さ)` です。

```bash
cd ~/ultimate-it-hands-on-advanced/1-workspace
touch 06-web/01-browser/cls.py
```

<!-- design:06-web/01-browser/cls.py -->
| 作るもの | すること |
|---|---|
| `GOOD` | `{"lcp": 2500, "inp": 200, "cls": 0.1}` |
| `clip(r, vw, vh)` | 四角のうち、表示（幅 `vw`・高さ `vh`）の中の部分。なければ `None` |
| `union_area(rects)` | 四角を合わせた面積（重なりは1回だけ数える。`None` は飛ばす） |
| `shift_score(viewport, moves)` | `moves` は `(前の四角, 後の四角)` のリスト。上の決まりで `(範囲の割合, 距離の割合, 値)` を返す。ずれた要素がなければ `(0.0, 0.0, 0.0)` |
| `cls(entries, gap=1000, max_window=5000)` | `entries` は `(時刻, 値, 直前に操作があったか)`。まとまりを作り、`(CLS, [(始まり, 終わり, 合計)])` を返す |
| `p75(values)` | 小さい順に並べ、`ceil(0.75 × 個数)` 番目の値。空なら `ValueError` |
| `is_good(metric, value)` | `GOOD` 以下なら `True` |
<!-- /design -->

```bash
python check.py A01-WEB-001-H1
```

チェックは、web.dev の例（0.75 × 0.25 ＝ 0.1875）も使います。

## 自分で作ろう　`A01-WEB-001-H2`

**作るファイル：** `06-web/01-browser/waterfall.py`

本物のブラウザはもっと複雑です。ここでは、次の**かんたんなモデル**で、読み込みの順番を計算します。

| モデルの決まり | 中身 |
|---|---|
| 読み始め | HTML は `html_ms` に届き、タグを文書の順に、時間0で読む |
| 取りに行く | タグにたどり着いた時刻から取り始め、`ms` かかる。`preload` なら `html_ms` から |
| CSS | 描画を止める。要素は、それより前の CSS が全部届くまで描けない |
| 属性なしの script | 届いて、それより前の CSS も届いてから、`exec` かけて実行。そのあいだ HTML を読むのを止める |
| `defer` | HTML を読み終えたあと、文書の順に、届いていて CSS もそろっていれば実行する。全部終わると DOMContentLoaded |
| `async` | 届いたら実行。HTML を読むのも、DOMContentLoaded も止めない |
| 描画 | 文字は、たどり着いて CSS がそろったとき。画像は、それに加えて画像が届いたとき。FCP はいちばん早いもの、LCP は `lcp` の要素 |

<!-- design:06-web/01-browser/waterfall.py -->
| 作るもの | すること |
|---|---|
| `simulate(html_ms, tags)` | `tags` は辞書のリスト（`kind`：`css`・`script`・`img`・`text`、`ms`、`mode`、`exec`、`preload`、`lcp`）。`{"fcp", "lcp", "parse_end", "dcl", "items"}` を返す。`items` は取りに行ったものの `{"i"（タグの番号）, "kind", "start", "end"}` |
| `lcp_parts(result, html_ms, tags)` | LCP を `{"ttfb", "load_delay", "load_duration", "render_delay"}` に分ける。LCP が文字なら、読み込みの2つは0 |
<!-- /design -->

```bash
python check.py A01-WEB-001-H2
```

## 測ってみよう

自分のブラウザで測ります。実験室は、`-p` でポートをつなぎます。

```bash
docker run --rm -it -p 8800:8800 -v "$PWD:/work" uitho-lab     # 1-workspace で
python3 /work/06-web/01-browser/tools/site.py 8800
```

ブラウザで `http://localhost:8800/` を開くと、右下に FCP・LCP・CLS・操作の時間が出ます。URL を変えて比べます（説明は `site.py` の先頭）。

| 開く URL | 見ること |
|---|---|
| `/?css=1500` | CSS が遅いと、最初の描画も遅れるか |
| `/?js=blocking&js_delay=2000` と `js=defer`・`js=async` | 開発者ツールの「Performance」で、HTML を読み終えた時刻 |
| `/?img=800&size=no` と `/?banner=1200` | CLS。`size` を消す、`reserve=yes` を足すと、どうなるか |
| `/?click=300` | 「注文する」を押したときの操作の時間 |

### この教材を作ったときに測った値

アプリに組みこまれたブラウザ（Chrome 156 系、表示 1024×768）で測りました。このブラウザでは、遅い画像やスクリプトが届くまで最初の描画が出なかったので、描画の時刻は自分のブラウザで確かめてください。

![scriptを2秒遅らせると、属性なしではHTMLを読み終えるのが2023ミリ秒、deferでは14ミリ秒でDOMContentLoadedが2025ミリ秒、asyncではどちらも20ミリ秒だった](img/browser-scripts.svg)
<p class="fig-caption">属性なしの script は、HTML を読むのを2秒止めた。</p>

| 試したこと | 結果 |
|---|---|
| script を2秒遅らせる | 属性なし：HTML を読み終えたのが2023ミリ秒。`defer`：14ミリ秒（DOMContentLoaded は2025）。`async`：20ミリ秒 |
| ブラウザが付けた印（`renderBlockingStatus`） | CSS と属性なしの script は `blocking`。`defer`・`async`・画像は `non-blocking` |
| CSS を1.5秒遅らせる | 最初の描画は1784ミリ秒。体の最後にあるインラインの script も CSS を待ち、HTML を読み終えたのは1529ミリ秒 |
| 写真に大きさを書かない | 写真が届いた834ミリ秒に、0.105 のずれ |
| お知らせの帯（180ピクセル）を1.2秒後に差しこむ | 0.144 のずれ。場所を先に取っておくと 0.0004 |
| 両方 | 2つのずれの間が1秒未満なので1つのまとまりになり、CLS 0.250 |
| 「注文する」の処理に300ミリ秒 | 操作の時間 336ミリ秒（処理なしでは48ミリ秒） |

!!! question "考えてみよう　`A01-WEB-001-Q2`"

    - 自分の速いパソコンで測った LCP が0.9秒でも、利用者の75パーセンタイルが目安を超えることがあるのは、なぜでしょうか。
    - 平均と75パーセンタイルでは、どちらが「遅くて困っている人」を見落としにくいでしょうか。

!!! info "現場では"

    開発者ツールや Lighthouse のように、決まった環境で測る「ラボのデータ」は、原因を探すのに使います。web.dev は、ラボの測定はフィールドの測定の代わりにならない、としています。利用者のブラウザで集めた値を、端末の種類ごとに75パーセンタイルで見ます。
    LCP の画像には `loading="lazy"` を付けず、`fetchpriority="high"` を考えます（web.dev）。画像や広告の場所は、`width`・`height` や `aspect-ratio`・`min-height` で先に取っておきます。

## AIの仕事を確かめよう

```text
メニューのページの表示を速くしたいです。HTML を直してください。
```

| 確かめること | どう確かめるか |
|---|---|
| LCP の画像に `loading="lazy"` を付けていないか | いちばん大きい画像を見る |
| 画像や後から出る部分の場所を取っているか | `width`・`height`・`aspect-ratio`・`min-height` |
| script の読み方 | 属性なしで head に置いていないか |
| 実際に | 直した HTML を `site.py` の作りに当てはめて、右下の値を比べる |

## レビューしよう　`A01-WEB-001-R1`

山田さんの報告：`06-web/01-browser/review/report.md`（会員のブラウザの値は `field.csv`）

- `cls.py` の `p75` で、スマホとパソコンに分けて LCP・INP・CLS を計算し、報告の2を確かめてください。
- 報告の1つずつについて、問題を説明し、直し方を書いてください。

## Claudeと答え合わせしよう

```text
A01-WEB-001-Q2
私の考え：
（ここに書く）
```

!!! essential "ここが大事"

    - CSS は描画を止め、属性なしの script は HTML を読むのを止める。`defer`・`async` で止めないようにできる
    - LCP 2.5秒・INP 200ミリ秒・CLS 0.1 が「良い」の目安。75パーセンタイルで、端末ごとに見る
    - ずれの値は「範囲の割合 × 距離の割合」。大きさや場所を先に取っておけば防げる
    - 自分の画面で1回測っただけでは分からない。利用者のブラウザの値で判断する

## よくあるつまずき

| 状況 | 確認すること |
|---|---|
| 範囲の割合が大きすぎる | 前と後の四角の重なりを、2回数えていないか。表示の外を切り取ったか |
| 大きさが変わっただけで、ずれと数える | 始まりの位置（`x`・`y`）が変わったものだけ数える |
| まとまりが分かれない | 前のずれからの間（1秒）と、まとまりの最初からの長さ（5秒）の両方を見る |
| 右下の値が出ない | ブラウザが PerformanceObserver の種類に対応しているか。ほかのブラウザでも試す |
| LCP が文字（`p`）になる | 画像がまだ届いていないか、画像より大きい文字のかたまりがある |

!!! next "次のレベル"

    次のレッスンでは、同じページを何度も取りに来させないための、HTTP のキャッシュと CDN を扱います。
