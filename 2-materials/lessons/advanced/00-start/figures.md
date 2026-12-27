# 図について

上級編では、4種類の図を使っています（[上級の歩き方](01-guide.md)）。このページでは、そのうち**画像生成AIで作ったイメージ図**を、作ったときの指示（プロンプト）と一緒に、すべて公開します。

「AIが何をやっているかを理解する」のが、上級編の理念の1つです。AIに何を頼み、AIが何を返したかを、読む人が自分で確かめられるようにしています。

## 作り方

| 項目 | 内容 |
|---|---|
| 使ったAI | Google Cloud の Vertex AI の `gemini-2.5-flash-image` |
| 決まり | 文字を入れない。正確さが要る図（数値・構造・手順）には使わない |
| 確かめ方 | 制作者が1枚ずつ目で見て、文字が入っていないか、誤解を招かないかを確かめる。だめなら指示を直して作り直す |
| 加工 | まわりの余白を切り落とし、大きさを縮めて、WebP形式で保存した |

どの画像にも、次の「絵の雰囲気をそろえる指示」を、プロンプトの前に付けています。

```text
A warm, friendly flat editorial illustration with soft shapes and a subtle paper grain. Palette: cream background, deep teal, coral, mustard yellow and charcoal. Simple stylized characters with small dot eyes, no realistic faces. Absolutely no text, letters, numbers, labels, logos or watermarks anywhere in the image.
```

!!! question "考えてみよう"

    下の画像とプロンプトを見比べてください。プロンプトに書いたのに絵にないもの、書いていないのに絵にあるものはありますか。
    画像生成AIは、指示を「そのとおりに描く」のではなく、学習した大量の絵から「ありそうな絵」を作ります。14章の「画像生成のしくみ」（任意）で、その中身を小さく作ります。

## 画像の一覧

### start-hero

![こもれび珈琲が全国のチェーンになり、たくさんの店とスマートフォンの注文が、一つの仕組みにつながっている様子](img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 00-start |
| 表している場面 | こもれび珈琲が全国のチェーンになり、たくさんの店とスマートフォンの注文が、一つの仕組みにつながっている様子 |
| 作った日 | 2026-12-25 |

```text
A bird's-eye view of a cozy Japanese coffee chain that has grown into many small shops across a stylized map of Japan. Thin glowing lines connect each shop and many smartphones held by customers to a single friendly cloud-shaped server in the center. A small team of engineers stands on a hill looking at the network with curiosity, holding a magnifying glass and a notebook.
```

### start-principles

![3つの場面。左は時計を分解して歯車を手に取る人、中央はホワイトボードの2つの案を見比べて考える人、右は透明なロボットの中の歯車や光の流れを虫めがねでのぞく人](img/principles.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 00-start |
| 表している場面 | 3つの場面。左は時計を分解して歯車を手に取る人、中央はホワイトボードの2つの案を見比べて考える人、右は透明なロボットの中の歯車や光の流れを虫めがねでのぞく人 |
| 作った日 | 2026-12-25 |

```text
A horizontal triptych of three gentle scenes side by side, separated by soft vertical gaps. Left scene: a curious person at a workbench carefully taking apart a mechanical clock, holding a small gear up to the light, tools spread out neatly. Middle scene: a person standing in front of a large blank whiteboard with two different simple diagrams made only of shapes and arrows, hand on chin, comparing them thoughtfully. Right scene: a person looking through a large magnifying glass into a friendly transparent robot whose body reveals glowing gears, wires and flowing light particles inside.
```

### start-tools-blueprint

![1枚の設計図から、まったく同じ形の作業台がいくつも組み立てられ、それぞれでエンジニアが同じ道具を使って作業している様子](img/blueprint.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 00-start |
| 表している場面 | 1枚の設計図から、まったく同じ形の作業台がいくつも組み立てられ、それぞれでエンジニアが同じ道具を使って作業している様子 |
| 作った日 | 2026-12-25 |

```text
A single large blueprint scroll on the left with simple geometric drawings of a workbench. Arrows of light flow from the blueprint to the right, where four identical workbenches stand in a row, each with exactly the same set of tools neatly arranged: a laptop, a small whale-shaped container box, a toolbox and a coffee cup. At each workbench a different small engineer works happily. The scene conveys that every workbench is built identically from one blueprint.
```

### start-measure-commute

![同じ道を毎日歩いて通勤する人。信号で待つ日、すいすい進む日、雨で遅れる日があり、手元のストップウォッチの時間が毎日少しずつ違う様子](img/commute.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 00-start |
| 表している場面 | 同じ道を毎日歩いて通勤する人。信号で待つ日、すいすい進む日、雨で遅れる日があり、手元のストップウォッチの時間が毎日少しずつ違う様子 |
| 作った日 | 2026-12-25 |

```text
A friendly comic-strip-like scene without borders showing the same commuter walking the same short route to a small coffee shop on five different days, arranged left to right. Day one: waiting at a red traffic light. Day two: walking briskly under sunshine. Day three: walking slowly in the rain with an umbrella. Day four: stopping to tie a shoelace. Day five: walking normally. Above each day floats a simple round stopwatch whose hand points to a slightly different angle. No digits on the stopwatches.
```

### aiml-hero

![大きな透明な機械の中に、光る点と糸が何層にも並び、小さなエンジニアたちがはしごに登って中をのぞき、つまみを調整している様子](../14-aiml/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 大きな透明な機械の中に、光る点と糸が何層にも並び、小さなエンジニアたちがはしごに登って中をのぞき、つまみを調整している様子 |
| 作った日 | 2026-12-25 |

```text
A huge friendly transparent machine shaped like a rounded glass cabinet stands in a cozy workshop. Inside it, many layers of small glowing round nodes are connected by fine threads of light, arranged in clear vertical layers from left to right. Several small engineers climb ladders and stand on platforms around the machine, peering inside with flashlights and magnifying glasses, and gently turning small knobs attached to the threads. A coffee cup sits on a nearby workbench with notebooks and simple tools.
```

### aiml-tasters

![試飲係が2列に並んで、前の列の意見を聞きながら味を判断し、最後の係の判定がずれていたら、伝令が後ろから前へ走って、各係に調整の度合いを伝えている様子](../14-aiml/img/tasters.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 試飲係が2列に並んで、前の列の意見を聞きながら味を判断し、最後の係の判定がずれていたら、伝令が後ろから前へ走って、各係に調整の度合いを伝えている様子 |
| 作った日 | 2026-12-25 |

```text
A cozy coffee tasting room seen from the side. On the left, two bags of coffee beans are the inputs. In the middle, a column of eight tasting judges each sips coffee, each with a small dial in hand showing how much they like it. On the right, one head judge combines their opinions and holds up a single dial. Along the bottom, a small messenger runs from right to left, back toward the judges, carrying small notes, symbolizing feedback flowing backward. Thin dotted lines connect each bean bag to every judge, and every judge to the head judge.
```

### aiml-slips

![コーヒーを作る持ち場が一列に並び、それぞれの持ち場が小さな伝票を残している。最後のカップから、点検係が伝票を集めながら列を逆向きに歩いている](../14-aiml/img/slips.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | コーヒーを作る持ち場が一列に並び、それぞれの持ち場が小さな伝票を残している。最後のカップから、点検係が伝票を集めながら列を逆向きに歩いている |
| 作った日 | 2026-12-25 |

```text
A long counter in a cozy coffee workshop seen from the side, with a row of five work stations from left to right: a bean grinder, a scale, a kettle pouring water, a mixing station, and a final cup on a saucer at the right end. At each station a worker has left a small blank paper slip pinned on a little stand, like a receipt of what they did. A small inspector character starts at the final cup on the right and walks to the left along the counter, collecting the blank slips one by one into a notebook, with faint footprints showing the backward path.
```

### aiml-beads

![長い糸に通した小さな玉の列を、小さな職人たちが見て、よく隣り合う玉の組をひもで束ねて大きな玉にしている。束ねた玉は棚に並べられている](../14-aiml/img/beads.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 長い糸に通した小さな玉の列を、小さな職人たちが見て、よく隣り合う玉の組をひもで束ねて大きな玉にしている。束ねた玉は棚に並べられている |
| 作った日 | 2026-12-25 |

```text
A long horizontal string of many small round beads in a few colors stretches across a cozy workshop table. Several small craftspeople walk along the string, find pairs of neighboring beads that appear together often, and tie each such pair into one bigger combined bead. Further along the string, some combined beads are tied again into even bigger ones. On a wooden shelf in the background, the combined beads are neatly lined up in small labeled-free boxes, like a growing dictionary of pieces.
```

### aiml-town

![上から見た町の地図。コーヒーカップ・ケーキ・ティーポットの形の建物が、種類ごとの地区に集まり、地区どうしを道がつないでいる](../14-aiml/img/town.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 上から見た町の地図。コーヒーカップ・ケーキ・ティーポットの形の建物が、種類ごとの地区に集まり、地区どうしを道がつないでいる |
| 作った日 | 2026-12-25 |

```text
A charming illustrated town map seen from directly above. Small buildings shaped like coffee cups cluster together in one neighborhood, buildings shaped like slices of cake cluster in another neighborhood, buildings shaped like teapots cluster in a third, and buildings shaped like sandwiches in a fourth. Winding paths connect the neighborhoods; neighborhoods that are similar are closer together. A tiny person with a compass stands at a crossroads, measuring the distance between two buildings.
```

### aiml-spotlight

![舞台に並んだ5枚の看板のうち、真ん中のプリンの看板に強いスポットライトが当たり、ほかの看板には弱い光が当たっている。客席の照明係が、手元のつまみで光の強さを調整している](../14-aiml/img/spotlight.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 舞台に並んだ5枚の看板のうち、真ん中のプリンの看板に強いスポットライトが当たり、ほかの看板には弱い光が当たっている。客席の照明係が、手元のつまみで光の強さを調整している |
| 作った日 | 2026-12-25 |

```text
A small cozy theater stage with five blank signboards standing in a row, each showing only a simple drawing of a different food or drink (a coffee cup, a slice of toast, a pudding, a bowl of soup, a latte), with no writing. From the audience seats, a lighting operator holds a control panel with several knobs. One bright spotlight beam falls strongly on the toast signboard, while the other signboards receive only faint dim light. The beams come from a single lamp that splits into five beams of different brightness.
```

### aiml-writer

![小さなロボットが机に向かい、長い巻物に色つきの玉を1つずつ置いていく。ロボットは、腕の先の虫めがねで、前に置いた玉を見返している](../14-aiml/img/writer.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | 小さなロボットが机に向かい、長い巻物に色つきの玉を1つずつ置いていく。ロボットは、腕の先の虫めがねで、前に置いた玉を見返している |
| 作った日 | 2026-12-25 |

```text
A small friendly robot sitting at a wooden desk in a cozy cafe back room, building a long horizontal paper scroll by placing small colored beads on it one at a time, left to right. The scroll already holds a long row of beads in a few colors. The robot holds the next bead in one hand, and with a magnifying glass on a thin arm it looks back at the earlier beads on the scroll. The unrolled part of the scroll ahead is still empty.
```

### aiml-wheel

![カフェのカウンターに置かれた回転盤。半分ほどを占める大きな区切り、中くらいの区切り、たくさんの細い区切りに分かれている。横で店員が丸いつまみを回している](../14-aiml/img/wheel.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェのカウンターに置かれた回転盤。半分ほどを占める大きな区切り、中くらいの区切り、たくさんの細い区切りに分かれている。横で店員が丸いつまみを回している |
| 作った日 | 2026-12-25 |

```text
A cafe counter with a large flat prize wheel standing upright, drawn like a pie chart seen from the front. One single teal slice covers almost half of the wheel. One coral slice covers about a quarter. One mustard slice covers about an eighth. The remaining part is split into many very thin slivers in pale colors. A small pointer sits at the top of the wheel. Next to the wheel, a cheerful barista turns a big round control knob mounted on a small stand. No numbers, letters or symbols anywhere.
```

### aiml-catalog

![カフェの奥の資料室で、小さなロボットが引き出しの並んだカード棚から数枚のカードを取り出し、カウンターの店員に手渡している。店員は、カードを見ながらお客さまに答えている](../14-aiml/img/catalog.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェの奥の資料室で、小さなロボットが引き出しの並んだカード棚から数枚のカードを取り出し、カウンターの店員に手渡している。店員は、カードを見ながらお客さまに答えている |
| 作った日 | 2026-12-25 |

```text
A cozy cafe with a small archive room at the back. A tall wooden card catalog cabinet with many small drawers stands there. A small friendly robot has pulled out one drawer and holds three blank index cards, handing them to a barista at the counter. The barista looks at the cards while talking with a smiling customer across the counter. The cards and drawers are blank with no writing.
```

### aiml-tasting

![カフェの作業台に、同じ形のカップが長い列で並んでいる。店員が一杯ずつ味見をして、カップを緑と赤の2つのトレイに分けている。横で小さなロボットが、次のカップを並べている](../14-aiml/img/tasting.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェの作業台に、同じ形のカップが長い列で並んでいる。店員が一杯ずつ味見をして、カップを緑と赤の2つのトレイに分けている。横で小さなロボットが、次のカップを並べている |
| 作った日 | 2026-12-25 |

```text
A cafe workbench with a long row of identical small coffee cups lined up in neat rows. A barista carefully tastes the cups one by one and sorts them into two trays, one green tray and one red tray. A small friendly robot beside the table keeps placing new cups at the end of the row. Calm, methodical mood of a quality check. No writing, no numbers, no labels anywhere.
```

### aiml-sand

![カフェのカウンターで、店員が小さなはけを使って、トレイいっぱいに散らばったコーヒーの粉を少しずつ寄せている。左のトレイでは粉が山になって散らばり、右に行くほど粉がコーヒーカップの絵の形にまとまっていく](../14-aiml/img/sand.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェのカウンターで、店員が小さなはけを使って、トレイいっぱいに散らばったコーヒーの粉を少しずつ寄せている。左のトレイでは粉が山になって散らばり、右に行くほど粉がコーヒーカップの絵の形にまとまっていく |
| 作った日 | 2026-12-25 |

```text
Three wooden trays lined up on a cafe counter from left to right. In the left tray, coffee grounds are scattered randomly all over. In the middle tray, a barista uses a small brush to gently sweep the grounds, and a rough shape is starting to appear. In the right tray, the grounds have formed a clean outline picture of a coffee cup. Calm, careful mood. No writing, no numbers, no labels anywhere.
```

### aiml-sticky

![カフェのカウンターに、分厚いレシピの本が開いて置かれている。本のページには手を加えず、店員が小さな付せんを数枚だけ貼って、自分の店に合わせた書き足しをしている](../14-aiml/img/sticky.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェのカウンターに、分厚いレシピの本が開いて置かれている。本のページには手を加えず、店員が小さな付せんを数枚だけ貼って、自分の店に合わせた書き足しをしている |
| 作った日 | 2026-12-25 |

```text
A thick, heavy recipe book lies open on a cafe counter. A barista carefully attaches a few small colored sticky notes onto its pages instead of rewriting the pages. A small stack of blank sticky notes is next to the book. The book pages show only abstract wavy lines, no readable text. Warm cafe interior. No writing, no numbers, no labels anywhere.
```

### aiml-relay

![カフェの長いカウンターで、数人の店員が1列に並び、1つのラテアートを順番に少しずつ直している。左の店員のカップはまだ形が崩れていて、右へ行くほど、きれいなハートになっていく](../14-aiml/img/relay.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェの長いカウンターで、数人の店員が1列に並び、1つのラテアートを順番に少しずつ直している。左の店員のカップはまだ形が崩れていて、右へ行くほど、きれいなハートになっていく |
| 作った日 | 2026-12-25 |

```text
A long cafe counter where five baristas stand in a row, passing one latte cup from left to right. Each barista adds a small careful touch to the latte art with a thin pick. The cup on the far left has messy foam, and the art gets gradually cleaner toward the right, ending as a neat heart. Warm, friendly flat illustration. No writing, no numbers, no labels anywhere.
```

### aiml-balance

![カフェのカウンターに大きな天びんがあり、店員が、太陽・かさ・カレンダーの形をしたおもりを、それぞれ皿に載せている。おもりの大きさは、それぞれ違う](../14-aiml/img/balance.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 14-aiml |
| 表している場面 | カフェのカウンターに大きな天びんがあり、店員が、太陽・かさ・カレンダーの形をしたおもりを、それぞれ皿に載せている。おもりの大きさは、それぞれ違う |
| 作った日 | 2026-12-25 |

```text
On a cafe counter stands a large old-fashioned balance scale. A barista is placing weights shaped like a sun, an umbrella, and a calendar onto the pans; the weights have clearly different sizes. A coffee cup sits at the pivot of the balance. Warm, friendly flat illustration. No writing, no numbers, no letters, no labels anywhere.
```

### comp-hero

![大きく切り開かれたコンピュータの断面の中に、小さな作業員たちの町がある。中央の工場ではベルトコンベアが流れ、まわりには大きさの違う倉庫が何段にも並んでいる](../01-comp/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | 大きく切り開かれたコンピュータの断面の中に、小さな作業員たちの町がある。中央の工場ではベルトコンベアが流れ、まわりには大きさの違う倉庫が何段にも並んでいる |
| 作った日 | 2026-12-25 |

```text
A huge cutaway view of a computer chip drawn as a miniature busy town. In the center, a small factory with a long conveyor belt where tiny workers pass boxes from station to station. Around the factory, storage buildings of increasing size are arranged in rings - a tiny shelf right next to the workers, a small shed, a bigger warehouse, and a very large distant warehouse connected by a long road with small delivery trucks. A coffee cup sits on the edge of the chip like a landmark. Bird's-eye isometric view.
```

### comp-guess

![長いベルトコンベアの途中に分かれ道があり、作業員が、箱が来る前に、どちらの道へ流すかをレバーで先に決めている。片方の道の先では、まちがえて流れた箱を、別の作業員が戻している](../01-comp/img/guess.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | 長いベルトコンベアの途中に分かれ道があり、作業員が、箱が来る前に、どちらの道へ流すかをレバーで先に決めている。片方の道の先では、まちがえて流れた箱を、別の作業員が戻している |
| 作った日 | 2026-12-25 |

```text
A long factory conveyor belt that splits into two paths at a fork. Before the boxes arrive at the fork, a worker standing on a small platform has already pulled a lever to choose one path, looking ahead with a confident guess. Many boxes are already moving down the chosen path. On the other side, a second worker sighs and carries back a few boxes that went down the wrong path, emptying them into a bin. Side view, clear and simple composition.
```

### comp-shelves

![カフェのカウンターで、店員がすぐ後ろの棚から豆を取っている。窓の外のずっと遠くには大きな倉庫があり、そこから長い道を、トラックと人が運んでくる](../01-comp/img/shelves.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | カフェのカウンターで、店員がすぐ後ろの棚から豆を取っている。窓の外のずっと遠くには大きな倉庫があり、そこから長い道を、トラックと人が運んでくる |
| 作った日 | 2026-12-25 |

```text
Inside a cozy cafe, a barista at the counter grabs a coffee bean jar from a tiny shelf right at their elbow. Behind the barista, a door opens to a back room with a bigger shelf full of jars, where a second staff member is walking to fetch something. Through a large window, far away on a hill, there is a huge warehouse, and a small delivery truck drives along a long winding road from the warehouse toward the cafe. The composition clearly shows near-small, middle, and far-huge storage.
```

### comp-wire

![カフェのレジから細い線路が伸び、色で区切られた小さな箱が、列車になって走っている。箱の1つには、ひびが入っている。線路の先で、係の人が虫めがねで箱を1つずつ調べ、棚にしまっている](../01-comp/img/wire.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | カフェのレジから細い線路が伸び、色で区切られた小さな箱が、列車になって走っている。箱の1つには、ひびが入っている。線路の先で、係の人が虫めがねで箱を1つずつ調べ、棚にしまっている |
| 作った日 | 2026-12-25 |

```text
From a cafe cash register on the left, a thin miniature railway track runs to the right. A long train of small boxes travels along it; each box is divided into a few colored segments like stripes. At the right end, an inspector with a magnifying glass examines each box one by one, and gently sets aside a single box that has a small crack, while the good boxes continue into a storage shelf. Side view, clean and simple composition.
```

### comp-ruler

![とても長い定規が遠くまで伸び、手前は目盛りが細かく、遠くは粗い。作業員が、粗い目盛りの間に落ちた豆を、どちらに寄せるか迷っている](../01-comp/img/ruler.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | とても長い定規が遠くまで伸び、手前は目盛りが細かく、遠くは粗い。作業員が、粗い目盛りの間に落ちた豆を、どちらに寄せるか迷っている |
| 作った日 | 2026-12-25 |

```text
A very long measuring ruler lies on the ground and stretches far into the distance in perspective. Near the viewer, the tick marks are very fine and densely packed; farther away, the gaps between tick marks become wider and wider. A small worker stands at a far part of the ruler, looking at a small coffee bean that has fallen between two widely spaced tick marks, and is deciding which tick mark to push it to. Clean, simple composition with lots of empty space.
```

### comp-twins

![2枚のそっくりな会員カードが重なっている。虫めがねで見ると、片方の文字は小さなパズルの部品でできている。係の人が首をかしげている](../01-comp/img/twins.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | 2枚のそっくりな会員カードが重なっている。虫めがねで見ると、片方の文字は小さなパズルの部品でできている。係の人が首をかしげている |
| 作った日 | 2026-12-25 |

```text
Two membership cards that look exactly identical lie side by side on a cafe counter. A large magnifying glass hovers over one of them, and through the lens the printed characters on that card are revealed to be assembled from several small separate puzzle pieces, while the other card's characters are single solid shapes. A small cafe staff member stands nearby, tilting their head, puzzled. Clean, simple composition with lots of empty space. The cards show no readable text, only abstract blocky glyph shapes.
```

### comp-cards

![店員が指示カードの束を持ち、隣の人が1杯ずつ注いでいる。横では、機械が並んだカップをまとめて処理している](../01-comp/img/cards.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | 店員が指示カードの束を持ち、隣の人が1杯ずつ注いでいる。横では、機械が並んだカップをまとめて処理している |
| 作った日 | 2026-12-25 |

```text
Inside a cafe kitchen. On the left, a staff member holds a tall stack of small instruction cards, flips them over one at a time and reads each one aloud, while a second staff member next to them performs each tiny step separately, such as picking up one cup or pouring a little. On the right, a compact machine processes a whole tray of cups at once in a single motion. Clean, simple composition with lots of empty space. The cards show only simple abstract icons, no readable text.
```

### os-hero

![建物の断面。上の階では店員たちが机で働き、下の左右には倉庫と郵便室がある。真ん中の窓口を通って、頼みごとが上下に行き来している](../02-os/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 建物の断面。上の階では店員たちが机で働き、下の左右には倉庫と郵便室がある。真ん中の窓口を通って、頼みごとが上下に行き来している |
| 作った日 | 2026-12-25 |

```text
A cutaway illustration of a large building. On the upper floor, many small cafe staff members work at their own desks. On the lower floor there are a warehouse with shelves, an electrical room, and a mail room. Between the two floors there is a single service counter window, and small request slips pass down through the window and results come back up. Clean, simple composition with lots of empty space, no readable text.
```

### os-window

![窓口の係がはんこを押している。左の店員は小さな紙を1枚ずつ持って何度も往復し、右の店員は束をまとめて1回で渡している](../02-os/img/window.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 窓口の係がはんこを押している。左の店員は小さな紙を1枚ずつ持って何度も往復し、右の店員は束をまとめて1回で渡している |
| 作った日 | 2026-12-25 |

```text
A service counter window inside a building. On the left, a cafe staff member walks back and forth carrying one tiny paper slip at a time to the window, and the clerk behind the window stamps each slip one by one; a long queue of small trips is suggested by footprints. On the right, another staff member hands a whole thick bundle of papers through the window in one go. Clean, simple composition with lots of empty space, no readable text.
```

### os-hotel

![受付の台から、とても長い台帳が床まで伸びている。後ろの建物では、明かりのついた部屋は一部だけ。係が、新しい客のために部屋の明かりをつけている](../02-os/img/hotel.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 受付の台から、とても長い台帳が床まで伸びている。後ろの建物では、明かりのついた部屋は一部だけ。係が、新しい客のために部屋の明かりをつけている |
| 作った日 | 2026-12-25 |

```text
A hotel front desk with a very long guest ledger book listing a huge number of room numbers, unrolling off the desk. Behind the desk, a cutaway view of the hotel building shows that only a small portion of the rooms have their lights on, while most rooms are dark. A clerk is reaching up to switch on the light of one more room as a new guest arrives. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image; the building has no name sign.
```

### os-tray

![店員が注文の紙を受け箱に入れ、もう1人が紙の束を金庫に移している。電球がちらつき、金庫に入っていない紙が飛ばされている](../02-os/img/tray.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 店員が注文の紙を受け箱に入れ、もう1人が紙の束を金庫に移している。電球がちらつき、金庫に入っていない紙が飛ばされている |
| 作った日 | 2026-12-25 |

```text
A cozy office scene in flat illustration style. A clerk drops paper order slips into an open in-tray on a desk. In the back, a sturdy safe; another worker occasionally carries a bundle of slips from the tray into the safe. The room lights are flickering as if a power cut is starting, and the loose slips in the open tray are about to blow away, while the slips inside the safe are secure. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-hero

![家のような小さな店がいくつもあり、道路でつながっている。道路の上を小さな車が行き来している。右上の遠い店への道には、車が並んで詰まっている](../03-net/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 家のような小さな店がいくつもあり、道路でつながっている。道路の上を小さな車が行き来している。右上の遠い店への道には、車が並んで詰まっている |
| 作った日 | 2026-12-25 |

```text
A bird's-eye view flat illustration of a small town with several little cafe shops and one central kitchen building, all connected by winding roads. Small delivery vans carrying colorful little boxes travel along the roads in both directions. The road to a far-away shop is long and has a small traffic jam on it. Warm, friendly colors, clean simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-parcels

![ベルトコンベアの横で、係が紙を持って棚を見ている。棚の箱の列には1つ分のすき間があり、1つの箱は床に落ちている。左では、別の人が箱を持って送り直そうとしている](../03-net/img/parcels.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | ベルトコンベアの横で、係が紙を持って棚を見ている。棚の箱の列には1つ分のすき間があり、1つの箱は床に落ちている。左では、別の人が箱を持って送り直そうとしている |
| 作った日 | 2026-12-25 |

```text
Flat illustration. A receiving clerk stands at the end of a conveyor belt where colorful boxes arrive one after another and are lined up in order on a shelf. One box has fallen off the conveyor earlier and lies on the floor, leaving a clear one-box gap in the neat row on the shelf. The clerk points at the gap and holds up a blank paper slip toward a distant sender who is about to send a replacement box. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-pipe

![倉庫から遠くの店まで、長い透明な管がのびている。管の中を箱が流れ、店の人は紙飛行機で返事を返している。倉庫の人は、返事が来るまで次の箱を手に持って待っている](../03-net/img/pipe.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 倉庫から遠くの店まで、長い透明な管がのびている。管の中を箱が流れ、店の人は紙飛行機で返事を返している。倉庫の人は、返事が来るまで次の箱を手に持って待っている |
| 作った日 | 2026-12-25 |

```text
Flat illustration. A long transparent pipe stretches across gentle hills from a warehouse on the left to a small shop far away on the right. Colorful boxes travel inside the pipe toward the shop, spaced apart with empty stretches between them. At the shop end, a person sends small paper airplanes back toward the warehouse along the top of the pipe. At the warehouse end, a worker stands holding the next boxes, waiting for the paper airplanes to arrive. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-tls

![店の裏口で、係が本を開き、丸い印のバッジを持つ配達員と見くらべている。三角の印を掲げる別の配達員は、鍵のかかった箱を持っている。遠くの街灯のそばで、フードの人が様子を見ている](../03-net/img/tls.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 店の裏口で、係が本を開き、丸い印のバッジを持つ配達員と見くらべている。三角の印を掲げる別の配達員は、鍵のかかった箱を持っている。遠くの街灯のそばで、フードの人が様子を見ている |
| 作った日 | 2026-12-25 |

```text
Flat illustration. At the back door of a small cafe, a calm guard compares a delivery person's badge with a stamp seal kept in a little book; the badge seal and the book seal match, and the delivery person carries a locked metal box. A few steps behind, a second person in a similar uniform holds a badge with a clearly different seal shape and is being stopped by a raised hand. A hooded figure leans on a lamppost in the distance, watching, but can only see the outside of the locked box. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-hol

![左では、色の違う箱が1本のベルトにぎっしり並び、先頭で係が落ちた箱を拾っている。右では、3本のベルトに箱がまばらに流れ、2本のベルトの端で係が箱を扱っている](../03-net/img/hol.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 左では、色の違う箱が1本のベルトにぎっしり並び、先頭で係が落ちた箱を拾っている。右では、3本のベルトに箱がまばらに流れ、2本のベルトの端で係が箱を扱っている |
| 作った日 | 2026-12-25 |

```text
Flat illustration split into two halves by a thin vertical gap. Left half - one wide conveyor belt carries many small parcels of three different colors mixed together toward a counter; one parcel has fallen off near the front, and a worker has stopped the whole belt to pick it up, so every parcel behind it is waiting. Right half - three narrow separate conveyor belts, each carrying parcels of a single color toward the same kind of counter; one belt is stopped because a parcel fell off, while the other two belts keep moving. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-lb

![3つの受付が並んでいる。左の受付は空いていて、真ん中では1人が注文している。右の受付の前には長い列ができている。左では、案内の人が客を受付へ手で案内している](../03-net/img/lb.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 3つの受付が並んでいる。左の受付は空いていて、真ん中では1人が注文している。右の受付の前には長い列ができている。左では、案内の人が客を受付へ手で案内している |
| 作った日 | 2026-12-25 |

```text
Flat illustration of a busy cafe with three order counters side by side. At the entrance, a guide with an open palm directs a line of customers toward the counters. The left and middle counters each have a clerk working and a short line. At the right counter, the clerk has stopped and is looking at a frozen register, and a long line of customers has built up in front of it. The guide is pointing the next customer toward the middle counter with the shortest line. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-dns

![左に、窓のシャッターが閉まった古い店と、引っ越しのトラックがある。右には新しい店がある。6人の客は手元のメモを見ながら古い店の前を歩き、1人だけが新しい店へ向かっている](../03-net/img/dns.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 左に、窓のシャッターが閉まった古い店と、引っ越しのトラックがある。右には新しい店がある。6人の客は手元のメモを見ながら古い店の前を歩き、1人だけが新しい店へ向かっている |
| 作った日 | 2026-12-25 |

```text
Flat illustration of a small street. On the left, an old cafe building with its shutters closed and a moving truck parked in front of it. On the right, far down the street, a bright new cafe building that is open. In the foreground, several customers each look at a small paper memo card in their hands; most of them are walking toward the closed old cafe on the left, and only one customer, holding a fresh memo card, walks toward the new cafe on the right. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-bgp

![下に小さな店があり、そこから2本の道が、左右の大きな倉庫へのびている。左の道は倒れた木でふさがれ、トラックは右の道を通って店へ向かっている。倉庫の先には家が並んでいる](../03-net/img/bgp.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 下に小さな店があり、そこから2本の道が、左右の大きな倉庫へのびている。左の道は倒れた木でふさがれ、トラックは右の道を通って店へ向かっている。倉庫の先には家が並んでいる |
| 作った日 | 2026-12-25 |

```text
Flat isometric illustration seen from slightly above, wordless picture. A tiny building with a striped awning sits at the bottom center. Two separate roads lead up from it, one to a large warehouse building on the left and one to a large warehouse building on the right. From each warehouse, more roads branch out to clusters of small houses in the distance. The road between the tiny building and the left warehouse is blocked by a fallen tree, and small trucks from the houses are driving around through the right warehouse to reach the tiny building. All buildings and trucks are plain blocks of color with blank walls. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### net-incident

![左に低いトンネルがあり、小さな車が通り抜けている。手前には、箱を高く積んだトラックが止まっている。右では、大きな壁の前で、係の人が旗を振っている](../03-net/img/incident.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 03-net |
| 表している場面 | 左に低いトンネルがあり、小さな車が通り抜けている。手前には、箱を高く積んだトラックが止まっている。右では、大きな壁の前で、係の人が旗を振っている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. A road leads into a low tunnel. Small vans pass through the tunnel easily. In front of the tunnel entrance, a large truck carrying a tall stack of boxes has stopped because the stack is taller than the tunnel; the driver keeps backing up and trying again. Beside the tunnel, a guard waving a flag to warn the driver stands behind a tall solid wall, so the driver cannot see the guard. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-cache

![右上の丘に大きな建物があり、長い道でつながっている。手前には箱を並べた小屋がいくつもあり、自転車が箱を運んでいる。係の人が箱を確かめている](../06-web/img/cache.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 右上の丘に大きな建物があり、長い道でつながっている。手前には箱を並べた小屋がいくつもあり、自転車が箱を運んでいる。係の人が箱を確かめている |
| 作った日 | 2026-12-25 |

```text
Flat illustration seen from slightly above, wordless picture. Far away on the right, a large central kitchen building on a hill. In the foreground, several small storage sheds stand near many small shops. Each shed has shelves stocked with identical boxes. Small delivery bikes take boxes from the nearby sheds to the shops in a moment, while one long truck slowly drives the long road from the distant central kitchen to refill a shed. A worker at one shed checks a box against a clipboard with a simple tick mark. All buildings are plain blocks of color with blank walls. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-hero

![左に3つの小さな店があり、店員がタブレットを持っている。右に大きな建物がある。そのあいだを封筒が線に乗って行き来し、門の前では係の人が、鍵を掲げた人を確かめている。左上の雲には箱が積まれている](../06-web/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 左に3つの小さな店があり、店員がタブレットを持っている。右に大きな建物がある。そのあいだを封筒が線に乗って行き来し、門の前では係の人が、鍵を掲げた人を確かめている。左上の雲には箱が積まれている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. On the left, several small shops; staff inside hold tablets. On the right, a large central building. Between them, glowing thin lines carry small envelopes and small boxes back and forth through the air. In the middle, a small gatehouse where a guard checks a key held up by a courier. Above, a small cloud-shaped storage holds stacks of boxes close to the shops. All buildings are plain blocks of color with blank walls, screens show only simple shapes. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-api

![左の家には細長い郵便受けがあり、配達の人が持つ星の形の荷物は入らない。右の家には星の形の口がある。台車には、四角い箱と星の荷物の両方が積んである](../06-web/img/api.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 左の家には細長い郵便受けがあり、配達の人が持つ星の形の荷物は入らない。右の家には星の形の口がある。台車には、四角い箱と星の荷物の両方が積んである |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. A delivery person holds a new, wide, star-shaped package in front of an old small house whose mail slot is a narrow rectangle, so the package cannot go in. Next to it, a new house has a wide star-shaped slot. Behind the delivery person, a cart carries both the old narrow rectangular packages and the new star-shaped packages, so both houses can receive mail. All buildings are plain blocks of color with blank walls. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-oauth

![右の受付で、係の人が客にカードの鍵を渡している。左では客がカードで扉を開け、緑の明かりがついている。真ん中では、帽子の人が別のカードを当て、赤い明かりがついている](../06-web/img/oauth.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 右の受付で、係の人が客にカードの鍵を渡している。左では客がカードで扉を開け、緑の明かりがついている。真ん中では、帽子の人が別のカードを当て、赤い明かりがついている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. At a hotel-like front desk on the right, a receptionist checks a guest's face and hands over a plain room key card. On the left, the guest uses the key card at a door of a small room; the door has a card reader with a small green light. In the middle, a suspicious person in a hat tries to use a copied card at another door, and that door's reader shows a red light. No master key is given to anyone. All objects are plain blocks of color, cards are blank. Clean, simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-passkey

![左に、棒で支えた見せかけの扉があり、その陰で人が釣りざおを垂らしている。右では、人が大きな鍵を、本物の扉の鍵穴に合わせようとしている](../06-web/img/passkey.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 左に、棒で支えた見せかけの扉があり、その陰で人が釣りざおを垂らしている。右では、人が大きな鍵を、本物の扉の鍵穴に合わせようとしている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. On the right, a real shop door with a lock shaped exactly like a unique key; a person holds that unique key, which fits only this lock. On the left, a fake look-alike door made of flat painted cardboard, propped up by sticks; a sneaky figure behind it holds a fishing rod with a hook dangling in front of the fake door, trying to catch keys. The person's key does not fit the fake door's keyhole at all. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-realtime

![左では、店員が何度も厨房の入口へ歩いて聞きに行き、床に足あとが残っている。真ん中では、厨房から筒が伸び、中を小さな入れ物が流れてくる。右では、厨房の人と店員が糸電話で話している](../06-web/img/realtime.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 左では、店員が何度も厨房の入口へ歩いて聞きに行き、床に足あとが残っている。真ん中では、厨房から筒が伸び、中を小さな入れ物が流れてくる。右では、厨房の人と店員が糸電話で話している |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, split into three side-by-side panels of the same small restaurant counter and a central kitchen. Left panel, a waiter keeps walking back and forth to the kitchen to ask, worn out footprints on the floor. Middle panel, a long pneumatic tube runs from the kitchen to the counter and small capsules slide down it one after another to a waiting waiter. Right panel, the kitchen and the counter are connected by a taut string telephone made of two cups, both a cook and a waiter talking into their cups. Clean, simple composition with plenty of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-browser

![舞台の上で、係の人たちが背景の幕を運び、机を置き、明かりを立てている。額縁はまだ空で、いすが傾いている。客席では、客が飲み物を飲みながら待っている](../06-web/img/browser.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 舞台の上で、係の人たちが背景の幕を運び、机を置き、明かりを立てている。額縁はまだ空で、いすが傾いている。客席では、客が飲み物を飲みながら待っている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. A small theater stage seen from the audience. Stagehands are setting up the scene behind a half-open curtain - one carries a painted backdrop, another places a table, another waits holding a large framed picture that has not arrived on its hook yet. In the front row, a customer with a coffee cup is waiting and looking at a watch. On the stage, a lamp has just been placed and pushes a chair to the side so it shifts position. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-profile

![左に箱の山がある。台所で3人の料理人が働き、その横で人がカメラで写真を撮っている。右の板には、撮った写真が並んでいる](../04-prog/img/profile.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左に箱の山がある。台所で3人の料理人が働き、その横で人がカメラで写真を撮っている。右の板には、撮った写真が並んでいる |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. A busy cafe kitchen seen from above like a floor plan, with several cooks at stations. A manager stands at the side with a camera taking a snapshot every moment, and beside the manager a pinned board of snapshot photos where most photos show the same single cook digging through a huge messy pile of boxes to find one item. The other cooks work quickly and smoothly. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-hero

![作業台の上で、木の箱のふたが開き、中の歯車と引き出しが見えている。1人が虫めがねで中をのぞき、ストップウォッチを持っている。右の人は、小さな積み木を木の形の棚に並べている](../04-prog/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 作業台の上で、木の箱のふたが開き、中の歯車と引き出しが見えている。1人が虫めがねで中をのぞき、ストップウォッチを持っている。右の人は、小さな積み木を木の形の棚に並べている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture. A workshop table with the cover of a large wooden machine opened, showing gears, drawers and small sorting trays inside. A person with a magnifying glass looks inside, another person holds a stopwatch, and a third arranges small blocks into neat stacks and a tree-shaped rack. Warm, calm mood. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-memory

![左では、倉庫に箱が天井まで詰まり、人が両手を上げて困っている。右では、ベルトコンベアで流れてくる箱を、人が1つずつ見て、板に書きとめている](../04-prog/img/memory.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左では、倉庫に箱が天井まで詰まり、人が両手を上げて困っている。右では、ベルトコンベアで流れてくる箱を、人が1つずつ見て、板に書きとめている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, two scenes side by side. Left, a small storeroom completely overflowing with paper boxes piled to the ceiling, the door bulging and one worker squeezed against the wall. Right, the same small storeroom tidy, a worker takes one box at a time from a moving conveyor belt, notes a tally on a small board, and passes the box out the other side. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-structures

![左では、人が棚の小さな区画に荷物を直接入れている。中では、木箱の山のいちばん上の箱を持ち上げている。右では、木の形の本棚で2人が本を並べている](../04-prog/img/structures.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左では、人が棚の小さな区画に荷物を直接入れている。中では、木箱の山のいちばん上の箱を持ち上げている。右では、木の形の本棚で2人が本を並べている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, three storage scenes in a row inside a cafe back office. Left, a wall of small numbered-looking cubby lockers where a worker drops a parcel straight into one cubby (no visible numbers). Middle, a pyramid of stacked crates where a worker lifts the single crate from the very top. Right, a tall bookshelf shaped like a branching tree where a worker runs a finger along one branch of neatly ordered books. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-algo

![左では、店員がカップの列を、1つのカップを境にして2つの組へ分け、下でさらに枝分かれさせている。右では、カップを1つずつしか分けられず、長い階段のように並んでいる](../04-prog/img/algo.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左では、店員がカップの列を、1つのカップを境にして2つの組へ分け、下でさらに枝分かれさせている。右では、カップを1つずつしか分けられず、長い階段のように並んでいる |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, two scenes side by side in a cafe storeroom. Left, a worker splits a row of mixed-height cups into two groups around one chosen cup, and the groups are split again below in a neat branching pattern. Right, the same worker faces an already perfectly ordered row of cups and splits off only one cup at a time, forming a very long staircase of steps going down off to the right, looking tired. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-types

![壁に丸・四角・三角の穴がある。左の料理人が丸い皿を丸い穴に通し、三角の穴には四角い板が引っかかっている](../04-prog/img/types.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 壁に丸・四角・三角の穴がある。左の料理人が丸い皿を丸い穴に通し、三角の穴には四角い板が引っかかっている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, a cafe kitchen pass-through counter with a row of differently shaped openings (round, square, triangle) like a shape-sorter, built into a wall. A cook on one side pushes dishes of matching shapes through; one dish with the wrong shape is stopped at the opening before it reaches the dining side, while another cook on the far side receives the correctly shaped dishes calmly. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-dsl

![店長が記号の札をカウンターに並べている。横の機械が札を受け取り、窓の中で枝分かれした木の形に並べ、下から1つの答えを出している](../04-prog/img/dsl.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 店長が記号の札をカウンターに並べている。横の機械が札を受け取り、窓の中で枝分かれした木の形に並べ、下から1つの答えを出している |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, a cafe store manager places a row of simple colored tiles with abstract symbols (circles, bars, small arrows, no letters) on a counter. Next to her, a small friendly machine with a funnel on top takes the tiles, sorts them into a little branching tree of tiles inside a glass window, and at the bottom drops out a single coin-like token onto a tray. The machine sits inside a fenced box, separated from shelves of other equipment behind the fence. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-testing

![左では、検査の係は皿の通過だけをチェックし、ひびの入った皿が流れていく。右では、係がわざと料理に塩を足し、味見する人がその皿を指さしている](../04-prog/img/testing.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左では、検査の係は皿の通過だけをチェックし、ひびの入った皿が流れていく。右では、係がわざと料理に塩を足し、味見する人がその皿を指さしている |
| 作った日 | 2026-12-25 |

```text
Flat illustration, wordless picture, a cafe kitchen inspection scene. On the left, an inspector checks only that every plate passed through the kitchen door, ticking boxes, while a plate with a hidden crack slips by. On the right, another inspector deliberately puts a small flaw into one dish (a pinch of salt from a shaker) and watches whether the taster at the counter notices it, the taster frowning and pointing at that dish. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-design

![左の機械はコードが絡み合い、トースターを動かすと、ほかの機械まで引っぱられる。右の機械はそれぞれ壁のコンセントにつながり、店員も笑顔でトースターを差しかえている](../04-prog/img/design.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左の機械はコードが絡み合い、トースターを動かすと、ほかの機械まで引っぱられる。右の機械はそれぞれ壁のコンセントにつながり、店員も笑顔でトースターを差しかえている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture, two cafe counters side by side. On the left, a coffee machine, a toaster and a kettle are hardwired straight into the wall with a messy tangle of cables, and a worried staff member tries to pull one appliance out while the cables drag the others along. On the right, the same appliances are plugged into neat standard wall outlets, and a smiling staff member easily unplugs the toaster and plugs in a new one. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-package

![左の3つの店は、ソースの作り方を手で写し、ソースの色がそれぞれ違う。右の中央の厨房は、同じソースを同じびんに詰める。配達の人がそれをまとめて運ぶ](../04-prog/img/package.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 左の3つの店は、ソースの作り方を手で写し、ソースの色がそれぞれ違う。右の中央の厨房は、同じソースを同じびんに詰める。配達の人がそれをまとめて運ぶ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. On the left, three cafe branch kitchens each copy a sauce recipe by hand onto scraps of paper, and their sauces come out in slightly different colors. On the right, a central kitchen packs the same sauce into identical sealed jars with a small colored label and a checklist card, and a delivery person carries a crate of identical jars to the three branches. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### prog-legacy

![営業中の店で、作業の人は棚や椅子の写真を撮る。もう1人は写真と見比べながら、床板を1枚だけ取りかえている。客はそのままコーヒーを飲んでいる](../04-prog/img/legacy.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 04-prog |
| 表している場面 | 営業中の店で、作業の人は棚や椅子の写真を撮る。もう1人は写真と見比べながら、床板を1枚だけ取りかえている。客はそのままコーヒーを飲んでいる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture, renovating an old wooden cafe while it stays open. A worker first takes photos and measurements of every shelf and chair with a camera and a tape measure, then replaces just one old floor board at a time, comparing it with a photo held in the other hand. Customers keep sitting at their tables drinking coffee. In the background, a faint dotted outline suggests the whole building could have been torn down instead, but it was not. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-hero

![壁一面に小さな引き出しが並び、どれも封で閉じてある。引き出しどうしは糸でつながる。左の人が封筒をしまう。右の人は虫めがねで封を見ている](../05-git/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 壁一面に小さな引き出しが並び、どれも封で閉じてある。引き出しどうしは糸でつながる。左の人が封筒をしまう。右の人は虫めがねで封を見ている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A large wooden archive room in a cafe's back office. Rows of small identical drawers line the walls, each drawer closed with a wax seal stamp. In the center, a person places a new sealed envelope into a drawer, while a long thread runs from drawer to drawer like a chain, connecting newer drawers to older ones. A second person holds a magnifying glass up to a seal. Warm wood tones, plain blocks of color, clean simple composition with lots of empty space. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-internals

![店の棚のびんは、ふたに中身から作った指紋のような印がある。中身が同じ豆は、びん1つにまとめてある。左の板では、写真の札が古い札へ線でつながる。右の人は、ふたの印を虫めがねで確かめている](../05-git/img/internals.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 店の棚のびんは、ふたに中身から作った指紋のような印がある。中身が同じ豆は、びん1つにまとめてある。左の板では、写真の札が古い札へ線でつながる。右の人は、ふたの印を虫めがねで確かめている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe storeroom where every jar's lid is sealed with a unique fingerprint-like stamp made from the jar's contents. Two jars with exactly the same coffee beans share one single jar on the shelf instead of two. On a corkboard, a family-tree-like chart of photo cards, each card pointing with a string to an older card. A small paper tag hangs on the newest card. A person compares a stamp on a lid with a stamp on a card. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-leak

![左では作業の人が扉の鍵を新しいものに取りかえている。真ん中の人は掲示板から鍵の紙をはがす。右の2人の板や壁の絵には、同じ鍵の写しが残っている](../05-git/img/leak.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 左では作業の人が扉の鍵を新しいものに取りかえている。真ん中の人は掲示板から鍵の紙をはがす。右の2人の板や壁の絵には、同じ鍵の写しが残っている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe staff member realizes the shop's master key was left hanging on the public notice board outside. First, a locksmith is already changing the lock on the back door with a brand-new key. Behind, another staff member takes the key-shaped paper off the board, but faint copies of the same key are visible on a neighbor's photo, in a passerby's notebook, and on a delivery person's clipboard. Calm, orderly mood, clean simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-bisect

![長いカウンターにコーヒーのカップが遠くまで並ぶ。1人は列の途中のカップを味見する。もう1人はストップウォッチを持ち、同じカップを何度も確かめている](../05-git/img/bisect.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 長いカウンターにコーヒーのカップが遠くまで並ぶ。1人は列の途中のカップを味見する。もう1人はストップウォッチを持ち、同じカップを何度も確かめている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A long row of identical coffee cups on a very long counter, stretching into the distance. A barista tastes the cup exactly in the middle of the row with a small spoon, while the cups to one side are softly faded out as already checked. A second barista holds a stopwatch and tastes the same cup several times, writing tick marks on a small card without any text. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-release

![倉庫の門で、係の人が封つきの箱を受け取る。後ろの板には封の見本が貼ってある。棚には封をしたびんが並ぶ。左の人は封のない箱を抱えている](../05-git/img/release.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 倉庫の門で、係の人が封つきの箱を受け取る。後ろの板には封の見本が貼ってある。棚には封をしたびんが並ぶ。左の人は封のない箱を抱えている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. The back door of a cafe warehouse with a calm gatekeeper at a small desk. A delivery person hands over a sealed box, and the gatekeeper compares the wax seal on the box with a seal sample pinned on a board. Behind the gatekeeper, shelves hold numbered-looking but blank sealed jars glued firmly in place so they cannot be moved. Another person outside holds an unsealed box and is politely turned away. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### git-review

![山積みの木箱には、並べ替えただけの粉の袋が入っている。右の人は、ランプの下の小さな箱2つをルーペで調べる。箱には割れ目がある。左の人は山を小さなトレーに分けている](../05-git/img/review.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 05-git |
| 表している場面 | 山積みの木箱には、並べ替えただけの粉の袋が入っている。右の人は、ランプの下の小さな箱2つをルーペで調べる。箱には割れ目がある。左の人は山を小さなトレーに分けている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe kitchen inspector at a long table faces a huge pile of delivered crates. Most crates hold identical bags of flour that were only rearranged, and they are stacked neatly to one side after a quick glance. The inspector uses a magnifying glass on two small boxes set apart under a lamp, where one box has a tiny crack and a hidden hole in its lid. A colleague nearby sorts the big pile into small separate trays in a row. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-hero

![壁一面の棚に、同じ帳面がぎっしり並ぶ。左の人は、引き出しからカードを1枚抜いている。右の2人は1冊の帳面を同時に持つ。右下の小さなベルトは紙を箱へ運ぶ](../07-db/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 壁一面の棚に、同じ帳面がぎっしり並ぶ。左の人は、引き出しからカードを1枚抜いている。右の2人は1冊の帳面を同時に持つ。右下の小さなベルトは紙を箱へ運ぶ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. The back room of a cozy cafe turned into a tall archive. Rows of tall shelves full of identical ledgers reach the ceiling. In front, a wooden card catalog cabinet with many small drawers stands open, and a librarian pulls one card that points to a single shelf. On one side, two clerks reach for the same ledger at the same time and politely wait for each other. A small conveyor belt in the corner carries thin slips of paper into a sealed box for safekeeping. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-explain

![左の人は、棚の箱を1つずつ明かりで調べる。右の人は1つの箱だけを持って歩く。手前の机では、係の人が木の形の段取りの図を見ている。横には時計がある](../07-db/img/explain.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 左の人は、棚の箱を1つずつ明かりで調べる。右の人は1つの箱だけを持って歩く。手前の机では、係の人が木の形の段取りの図を見ている。横には時計がある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A large cafe warehouse seen from above at an angle. On the left, a tired worker walks down every long aisle, checking each box one by one with a flashlight. On the right, another worker uses a small card catalog drawer and walks straight to one shelf, picking a single box. In the foreground, a supervisor at a desk studies a step-by-step plan drawn as a simple tree of connected empty boxes on a large sheet, with a stopwatch beside it. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-btree

![上の段の引き出しは1つ。中の段は3つ。下の段にはたくさん並ぶ。はしごの上の人はカードを持つ。赤い点線は、上の段から下の段の1つへ続く。左の人は、あふれた引き出しのカードを分けている](../07-db/img/btree.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 上の段の引き出しは1つ。中の段は3つ。下の段にはたくさん並ぶ。はしごの上の人はカードを持つ。赤い点線は、上の段から下の段の1つへ続く。左の人は、あふれた引き出しのカードを分けている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A tall wooden cabinet of small drawers arranged like a family tree inside a cafe storeroom. One drawer at the top, a few drawers in the middle row, and a long bottom row of many drawers linked side by side by a red string. A librarian on a rolling ladder follows a path from the top drawer down to one bottom drawer, holding a single card. At the side, a helper is splitting one overstuffed drawer into two drawers, cards spilling slightly. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-window

![壁にレシートが並ぶ。2人が大きな木の枠を持つ。枠の中には、数枚のレシートが見える。右の人は、レシートを山に分けている。机のメモには、上がっていく線のグラフがある](../07-db/img/window.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 壁にレシートが並ぶ。2人が大きな木の枠を持つ。枠の中には、数枚のレシートが見える。右の人は、レシートを山に分けている。机のメモには、上がっていく線のグラフがある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Inside a cafe back office, a long wall shows a single row of many daily receipts pinned in order from left to right. A staff member holds up a large empty wooden picture frame in front of the wall so that exactly a handful of receipts are visible through it, and slides it one step to the right. Below the frame, a small notepad shows a simple line chart with a smooth curve. Another staff member on the right stacks receipts into separate piles by color. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-lock

![2つの戸棚のあいだで、店員2人が腕を組んで困っている。それぞれ自分の側の戸棚のかぎを持つ。後ろで、店長が砂時計を持って見ている](../07-db/img/lock.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 2つの戸棚のあいだで、店員2人が腕を組んで困っている。それぞれ自分の側の戸棚のかぎを持つ。後ろで、店長が砂時計を持って見ている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A narrow cafe back corridor with two storage cupboards side by side. Two staff members stand face to face in the corridor. One holds the key of the left cupboard and reaches toward the right cupboard; the other holds the key of the right cupboard and reaches toward the left cupboard. Both look stuck and puzzled, arms crossed over each other. In the background, a calm manager with a small hourglass in hand watches them. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-mvcc

![壁の掲示板に、紙が重ねて貼られている。左の人はカメラで掲示板を写す。右の店員は新しい紙を貼り、もう1人は落ちた古い紙をほうきで集める](../07-db/img/mvcc.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 壁の掲示板に、紙が重ねて貼られている。左の人はカメラで掲示板を写す。右の店員は新しい紙を貼り、もう1人は落ちた古い紙をほうきで集める |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe menu board on a wall, where an old paper card is not erased but a new card is pinned on top of it, slightly offset so the older cards underneath are still visible as a small stack. On the left, a customer reads the menu through a small handheld camera photo taken earlier, calmly. On the right, a staff member pins the newest card. At the bottom right, another staff member sweeps old fallen cards into a dustpan. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-migrate

![営業中のカフェ。左では、いつもどおり客に飲み物を出している。右では、古い棚の横に新しい棚を組み立て、店員がカップを少しずつ運ぶ。奥の古い棚には布がかけてある](../07-db/img/migrate.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 営業中のカフェ。左では、いつもどおり客に飲み物を出している。右では、古い棚の横に新しい棚を組み立て、店員がカップを少しずつ運ぶ。奥の古い棚には布がかけてある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A busy cafe that stays open while workers renovate it step by step. On the left, customers are served at the counter as usual. In the middle, a worker builds a new shelf next to the old shelf, and another worker carefully moves cups one tray at a time from the old shelf to the new shelf. On the right, the old shelf is partly covered with a cloth, ready to be removed later. Calm atmosphere, nobody is waiting. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-pitr

![店員が大きな帳簿を広げ、インクのしみのあるページの手前にしおりを挟んでいる。奥の窓の向こうでも同じ帳簿を写していて、そこにも同じしみがある](../07-db/img/pitr.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 店員が大きな帳簿を広げ、インクのしみのあるページの手前にしおりを挟んでいる。奥の窓の向こうでも同じ帳簿を写していて、そこにも同じしみがある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe staff member stands at a long table with a large thick logbook and a row of small numbered-looking blank cards laid out in order from left to right. She carefully turns back the pages of the logbook with a ribbon bookmark placed just before a page where a big ink spill is. Behind her, a second identical cafe counter is visible through a window, where a colleague copies the same entries a moment later. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-normal

![壁の大きな紙に同じ店の絵が何度も描かれ、2つだけ色がちがう。店員がカードを4つの箱に分けて入れ、となりでは黒板の集計を別の人が書きかえている](../07-db/img/normal.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 壁の大きな紙に同じ店の絵が何度も描かれ、2つだけ色がちがう。店員がカードを4つの箱に分けて入れ、となりでは黒板の集計を別の人が書きかえている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side of a cafe back office, a single enormous cluttered paper sheet hangs on a wall, with the same small store icon drawn many times, one copy painted a different color. Right side, a staff member neatly files small cards into four tidy labeled-looking boxes (blank labels), each box holding one kind of card. On a side desk, a small chalkboard with a quick tally of marks is being updated by a hurried colleague while another colleague waits in line behind them holding a card. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### db-storage

![店員が長い紙のロールに注文を書き足し、壁の板にも留める。別の人は板のカードを薄いファイルにして棚に並べ、もう1人が何冊かを1冊にまとめている。棚の手前にざるがある](../07-db/img/storage.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 07-db |
| 表している場面 | 店員が長い紙のロールに注文を書き足し、壁の板にも留める。別の人は板のカードを薄いファイルにして棚に並べ、もう1人が何冊かを1冊にまとめている。棚の手前にざるがある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe staff member quickly jots each new order on a long paper receipt roll that keeps growing (an append-only log), while also clipping the same order to a small corkboard. When the corkboard is full, a colleague neatly files its cards in sorted order into a thin binder and places it on a shelf with a row of similar binders, newest on the right. A third person at the end of the shelf merges several thin binders into one thick binder. A small sieve-like net sits in front of the shelf, catching questions before anyone opens a binder. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-hero

![ガラスで仕切った小部屋が、大きなかまどを囲んで並ぶ。どの部屋の料理人も自分の部屋だけを使い、外の人が目盛りを見ながら歩いている](../08-virt/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | ガラスで仕切った小部屋が、大きなかまどを囲んで並ぶ。どの部屋の料理人も自分の部屋だけを使い、外の人が目盛りを見ながら歩いている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A large open-plan cafe kitchen seen from above, divided into several small booths by translucent glass partitions on one shared floor. Each booth has its own little worktable and a meter dial on the wall, and the cooks inside can only see their own booth. All booths share one big oven at the center through small hatches. A manager walks a narrow aisle with a clipboard, turning a dial on one booth. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-build

![店員が透明な紙に描き、別の店員はついたての中に座っている。床には紙の束と板の束、蛇口と目盛りの付いた計器が置いてある](../08-virt/img/build.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | 店員が透明な紙に描き、別の店員はついたての中に座っている。床には紙の束と板の束、蛇口と目盛りの付いた計器が置いてある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe worker builds a small booth by hand from three kinds of parts laid on the floor - a stack of transparent sheets placed on top of each other like layered tracing paper (with one top sheet where the worker draws), a set of folding screens that block the view, and a water tap and a power dial with limits attached to the booth. Inside the finished booth a second worker sees only their own space. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-image

![透明な板を重ねた山を、虫めがねを持った人が横から見ている。上から見ると色の板で隠れている金色の鍵が、横からははっきり見える。隣には封をした封筒が天秤にのっている](../08-virt/img/image.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | 透明な板を重ねた山を、虫めがねを持った人が横から見ている。上から見ると色の板で隠れている金色の鍵が、横からははっきり見える。隣には封をした封筒が天秤にのっている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A stack of transparent sheets seen from the side, like a layered cake of glass plates. On one middle plate there is a small golden key, and on the plate above it someone has painted an opaque patch that hides the key when viewed from the top, but from the side the key is still clearly visible. A cafe inspector with a magnifying glass looks at the stack from the side and notices the key. Next to the stack, a sealed envelope with a wax seal sits on a small scale. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-compose

![壁の額に黄色と青の透明な板が重なっている。中央では料理人が生地をのせた盆を持ってオーブンの前で待ち、右では同じ姿の店員3人が1つのカウンターに並んでお客さんを迎えている](../08-virt/img/compose.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | 壁の額に黄色と青の透明な板が重なっている。中央では料理人が生地をのせた盆を持ってオーブンの前で待ち、右では同じ姿の店員3人が1つのカウンターに並んでお客さんを迎えている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe kitchen seen from the front. On the left wall hangs one plain recipe card, and two transparent colored sheets are being laid over it, one tinted yellow and one tinted blue, so the card underneath changes color where they overlap. In the middle, a large oven with a small round lamp; one cook waits patiently holding a tray of dough until the lamp turns green. On the right, three identical baristas stand side by side behind one long counter, and a single customer queue splits toward them. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-controller

![カウンターの受け皿に、カップが2つだけのっている。床には割れたカップがあり、輪の道を回る係が新しいカップを運んでいる。壁には、カップ3つの絵のカードと、丸い温度計の目盛りがある](../08-virt/img/controller.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | カウンターの受け皿に、カップが2つだけのっている。床には割れたカップがあり、輪の道を回る係が新しいカップを運んでいる。壁には、カップ3つの絵のカードと、丸い温度計の目盛りがある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe counter where exactly three coffee cups should always stand on a row of three round coasters. One coaster is empty because a cup has just fallen and broken on the floor. A small tireless helper character walks a circular path around the counter, glancing at a pinned card on the wall that shows a simple drawing of three cups, and is already carrying a fresh cup toward the empty coaster. On the wall, a round thermostat dial. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-vm

![左は大きな1つの換気扇の下で、低いガラスの仕切りごとに料理人が働く厨房。右は倉庫の中に、煙突のあるキッチンカーが並び、入り口の係が鍵を渡している。ベルトで箱が1台に運ばれていく](../08-virt/img/vm.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | 左は大きな1つの換気扇の下で、低いガラスの仕切りごとに料理人が働く厨房。右は倉庫の中に、煙突のあるキッチンカーが並び、入り口の係が鍵を渡している。ベルトで箱が1台に運ばれていく |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. On the left, one large shared kitchen where several cooks work at separate stations under a single big stove hood, divided only by low glass partitions. On the right, a row of small self-contained food trucks parked inside a large warehouse, each truck with its own little stove and chimney, and a warehouse manager at the entrance handing keys to each truck. A thin conveyor belt carries boxes from outside the warehouse into one truck through a small hatch. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-hero

![テーブルの上の小さな町。柵で囲まれた4つの地区に店が並び、細い線でつながっている。指し棒を持った人が地区を見回し、テーブルの端の天秤には硬貨とサーバーの箱がのっている](../09-cloud/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | テーブルの上の小さな町。柵で囲まれた4つの地区に店が並び、細い線でつながっている。指し棒を持った人が地区を見回し、テーブルの端の天秤には硬貨とサーバーの箱がのっている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe chain seen as a small model city on a large table, with several identical cafe buildings grouped into three separate fenced districts. Thin glowing lines connect the districts. A planner with a long pointer stands beside the table checking a gate at the entrance of one district, while a small scale on the table edge balances a pile of coins against a stack of tiny server boxes. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-review

![点検の係が鎖を引っぱると、1つの輪が細くて切れかけている。後ろでは同じコーヒーマシン2台が、脚の1本しかない小さな台にのっている。壁には色の違う丸い印が並ぶ](../09-cloud/img/review.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | 点検の係が鎖を引っぱると、1つの輪が細くて切れかけている。後ろでは同じコーヒーマシン2台が、脚の1本しかない小さな台にのっている。壁には色の違う丸い印が並ぶ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A building inspector at a cafe holds a chain made of six links in both hands and tugs it; five links are thick and strong, but one link in the middle is thin and about to break. Behind the inspector, two identical coffee machines stand on the same small table, and the table has one wobbly leg. On the wall, six simple round badges in different colors hang in a row. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-iam

![4つの門が並び、それぞれの門で係が色の違うカードを確かめている。最初の門の係は、誰でも止められる赤い札を持つ。最後の門の奥には、瓶の並ぶ棚がある](../09-cloud/img/iam.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | 4つの門が並び、それぞれの門で係が色の違うカードを確かめている。最初の門の係は、誰でも止められる赤い札を持つ。最後の門の奥には、瓶の並ぶ棚がある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A visitor walks along a corridor inside a cafe building that has a series of four gates one after another. At each gate a guard checks a different colored card the visitor holds up. One guard at the first gate holds a big red stop paddle that can halt anyone, while the other gates simply stay closed unless the right card is shown. At the end of the corridor is a small storeroom with a shelf of jars. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-layers

![3段の店。上の入り口では、係が客の持ち物を見て、バールを持った人を止めている。中の段には行きも帰りも調べる柵があり、盆を持った店員が柵の前にいる。下の段では、料理人が顔見知りの店員を通している](../09-cloud/img/layers.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | 3段の店。上の入り口では、係が客の持ち物を見て、バールを持った人を止めている。中の段には行きも帰りも調べる柵があり、盆を持った店員が柵の前にいる。下の段では、料理人が顔見知りの店員を通している |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe seen in cross-section with three layers of protection from the street to the kitchen. At the outer street gate a host reads what each customer is carrying and politely turns away one person hiding a crowbar. In the middle, a turnstile on the floor of the shop that checks every person both coming in and going out, where a waiter carrying a tray outward is stuck at the turnstile. At the kitchen door, a cook who remembers faces lets the same waiter back through. A camera on the ceiling quietly records everyone passing. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-regions

![海をはさんだ2つの店が、細い線でつながっている。手前の店の係が帳面の写しを鳥に渡し、向こうの店の係が同じ帳面に書き写している。手前には、部屋を分けたビルが建っている](../09-cloud/img/regions.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | 海をはさんだ2つの店が、細い線でつながっている。手前の店の係が帳面の写しを鳥に渡し、向こうの店の係が同じ帳面に書き写している。手前には、部屋を分けたビルが建っている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Two cafe buildings far apart on opposite sides of a wide sea, connected by a long thin cable. In the near cafe a clerk writes an order in a ledger and hands a copy to a carrier pigeon flying toward the far cafe, where another clerk copies it into an identical ledger. In the near cafe, a separate small room behind a locked door holds a different team, and an office building with several fenced sections stands nearby. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cloud-cost

![長いレシートを持って首をかしげる店主。出しっぱなしの蛇口・誰も使わない機械・箱を何度も送り出す窓口から硬貨がバケツに流れ、虫眼鏡を持った人がたどっている](../09-cloud/img/cost.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 09-cloud |
| 表している場面 | 長いレシートを持って首をかしげる店主。出しっぱなしの蛇口・誰も使わない機械・箱を何度も送り出す窓口から硬貨がバケツに流れ、虫眼鏡を持った人がたどっている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe owner looks at a long paper receipt unrolling across the floor, puzzled. Around the cafe, three things quietly drain coins into small buckets - a faucet left running into a sink, a big machine humming alone in a back room with nobody using it, and a delivery hatch through which the same heavy box is passed out again and again. A helper with a magnifying glass follows the coin trails back to each source. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-hero

![ふたをした料理がベルトで運ばれ、味見・機械の腕・鍵のない箱を握手で開ける場面を通り、窓の向こうの1つのテーブルだけに新しい料理が出される](../10-devops/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | ふたをした料理がベルトで運ばれ、味見・機械の腕・鍵のない箱を握手で開ける場面を通り、窓の向こうの1つのテーブルだけに新しい料理が出される |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A small cafe kitchen arranged like a careful assembly line. A small covered plate with a new dish travels along a conveyor through several stations - a taster checking a spoonful, a robot arm stamping a seal of approval, a locked box with no key being opened by a handshake, and finally a serving window where only one small table of guests gets the new dish first while the others still enjoy the old one. Calm, orderly, safe mood. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-deploy

![厨房の近くの1つのテーブルで2人が新しい料理を試し、店員が表情を見ている。ほかのテーブルはいつもの料理。横には青と緑の2つの扉と切りかえのレバー](../10-devops/img/deploy.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 厨房の近くの1つのテーブルで2人が新しい料理を試し、店員が表情を見ている。ほかのテーブルはいつもの料理。横には青と緑の2つの扉と切りかえのレバー |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe dining room seen from above. At one small table near the kitchen, two guests try a new dish while a staff member with a clipboard watches their faces closely; one guest frowns. At all the other tables, guests happily eat the familiar dish. A cook stands at the kitchen door ready to pull the new dish back. A second scene on the side shows two identical kitchens side by side, one blue and one green, with a single switch lever between them. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-workflow

![左では料理人が皿洗いから盛りつけまで1人で順に行う。右では3人が同じ量の皿を並んで受け持ち、棚のソースの瓶を使い、出口で1人が旗を持つ](../10-devops/img/workflow.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 左では料理人が皿洗いから盛りつけまで1人で順に行う。右では3人が同じ量の皿を並んで受け持ち、棚のソースの瓶を使い、出口で1人が旗を持つ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe kitchen before opening. On the left, one tired cook alone does every task in a long single line - washing, chopping, tasting, plating - while a big pile of identical dishes waits. On the right, the same kitchen reorganized - four cooks work side by side at equal stations each with a similar sized pile, a shelf of ready-made sauce jars saves time, and one supervisor holds a single green flag at the exit. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-oidc

![左では店員が落とした大きな鍵を怪しい人が拾い、箱には同じ合鍵が並ぶ。右では配達の人が裏口で写真付きの札を見せ、短い時間だけ使える紙の券を受け取る](../10-devops/img/oidc.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 左では店員が落とした大きな鍵を怪しい人が拾い、箱には同じ合鍵が並ぶ。右では配達の人が裏口で写真付きの札を見せ、短い時間だけ使える紙の券を受け取る |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side - a worried cafe worker drops a big heavy metal key on the street and a shadowy figure picks it up, while a pile of identical master keys sits in an open drawer. Right side - at a cafe back door, a delivery worker shows a small photo badge to a guard at a booth; the guard compares the badge with a reference card on the wall and hands over a small paper ticket with a little clock drawing that will soon fade away. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-terraform

![壁の3枚の少しずつ違う設計図を見比べて困る作業員。右には1つの設計図と色の札があり、色だけ違う同じ形の店が3つ並ぶ。台車が家具を運ぶ](../10-devops/img/terraform.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 壁の3枚の少しずつ違う設計図を見比べて困る作業員。右には1つの設計図と色の札があり、色だけ違う同じ形の店が3つ並ぶ。台車が家具を運ぶ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side - three slightly different hand-copied blueprints of the same small cafe building pinned to a wall, with small mismatched details, and a confused builder comparing them. Right side - one clean master blueprint in the center with three small cards beside it, each card showing only a different paint color swatch or size marker, and three identical small cafe buildings standing in a row, each painted differently. A moving cart carries furniture from an old box into a new labeled-free box without breaking anything. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-supply

![料理人が虫眼鏡で、届いた箱の封と伝票を壁の見本と比べる。材料の図が線でつながり、奥では封の違う箱を持つ人が入口に立つ](../10-devops/img/supply.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 料理人が虫眼鏡で、届いた箱の封と伝票を壁の見本と比べる。材料の図が線でつながり、奥では封の違う箱を持つ人が入口に立つ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A small cafe kitchen receiving a delivery box. The box has a wax seal and an attached shipping slip with a stamp, and a cook holds a magnifying glass comparing the seal and the slip against a reference card on the wall. Next to it, a plain board shows simple unlabeled shapes of ingredients (a sack, an egg, a jug, a bowl) connected by thin lines, with no text on any container. In the background, a suspicious delivery person in a hood tries to hand over a similar-looking box with a broken seal and is stopped at the door. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-policy

![皿が流れる台の上に3色の灯りの門があり、店長が札に判を押して通す。横では、止めずに試しの門を見ながら記録をとる人がいる](../10-devops/img/policy.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | 皿が流れる台の上に3色の灯りの門があり、店長が札に判を押して通す。横では、止めずに試しの門を見ながら記録をとる人がいる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe kitchen pass-through window where finished plates come out on a conveyor. A small inspection gate stands over the conveyor with three colored lamps (grey, yellow, red). Plates pass under the gate; one plate gets a grey lamp and passes, one gets a yellow lamp and a manager stamps a small card to let it through, one gets a red lamp and is pushed aside. On the side, a person quietly watches a trial gate on a second empty conveyor and makes tally marks with dots on a clipboard, without stopping anything. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### devops-ci-agent

![ガラスの部屋の中でロボットが紙の束を読み、仕上げた紙を小窓から人に渡す。人は確かめて板に貼る。金庫は部屋の外にある](../10-devops/img/ci-agent.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 10-devops |
| 表している場面 | ガラスの部屋の中でロボットが紙の束を読み、仕上げた紙を小窓から人に渡す。人は確かめて板に貼る。金庫は部屋の外にある |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A friendly robot helper working at a small desk inside a glass room in a cafe back office. The robot reads a stack of papers; one paper has a hidden folded note tucked inside it. The glass room has no cables going out, and a locked safe sits outside the glass room, out of the robot's reach. The robot hands a finished page through a small slot to a human manager outside, who reviews it before pinning it on a board. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### virt-k8s

![長い行列の前で、店長が赤に振れた目盛りを見て、奥からエプロンを結ぶ店員を呼ぶ。壁では品書きの板を掛けかえ、棚には新旧のレシピの綴りが並ぶ](../08-virt/img/k8s.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 08-virt |
| 表している場面 | 長い行列の前で、店長が赤に振れた目盛りを見て、奥からエプロンを結ぶ店員を呼ぶ。壁では品書きの板を掛けかえ、棚には新旧のレシピの綴りが並ぶ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A busy cafe counter during a rush. A long queue of customers in front. A floor manager watches a round gauge on the wall whose needle is in the red zone, and waves more baristas in from a back room; two new baristas are tying aprons while the others are already working. On the back wall a single menu board is being swapped by a staff member, and the baristas glance at it. On a shelf there is a binder of recipe cards with a bookmark, and an older binder kept next to it. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-threat

![配達の道を描いた地図を3人で囲む。1人は柵をまたぐ矢印を虫めがねで見て、1人はピンを立て、1人は店の模型の扉を押して確かめる](../11-sec/img/threat.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 配達の道を描いた地図を3人で囲む。1人は柵をまたぐ矢印を虫めがねで見て、1人はピンを立て、1人は店の模型の扉を押して確かめる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A small team gathered around a large table covered with a hand-drawn map of a cafe's gift-card delivery route, drawn with arrows between little boxes and dashed fence lines. One person points at an arrow crossing a dashed fence line and holds a magnifying glass over it; another person places small colored pins on several spots of the map; a third person stands at a small model shop on the side, gently pushing on its door to test whether it is locked. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-hero

![夜のカフェで、店員が鍵の引き出し・2枚の伝票・監視の画面・裏口の錠を確かめる。錠のかかった扉の外に、フードの人影がいる](../11-sec/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 夜のカフェで、店員が鍵の引き出し・2枚の伝票・監視の画面・裏口の錠を確かめる。錠のかかった扉の外に、フードの人影がいる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cozy cafe at night seen in cross-section. Inside, staff calmly check several things at once, one checks a locked drawer with a key card, one compares two receipts side by side, one looks at a security camera monitor showing simple shapes, one tests the back door. Outside the window, a shadowy figure in a hood is trying a side door that is firmly locked. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-web

![4つの場面。長い注文票を受けた料理人が金庫を開ける。頼まれた店員が裏の棚へ行く。会員証の客が書類に署名する。黒板に貼られた客の付箋を店員が読む](../11-sec/img/web.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 4つの場面。長い注文票を受けた料理人が金庫を開ける。頼まれた店員が裏の棚へ行く。会員証の客が書類に署名する。黒板に貼られた客の付箋を店員が読む |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe seen in cross-section with four small scenes side by side. In the first, a customer hands an order slip with an extra long scribbled tail to a cook who follows it and opens a safe. In the second, a staff member is sent by a customer to fetch a photo, and walks through a staff-only back door to a shelf of private boxes. In the third, a customer holding a membership card is led by a stranger's flyer to sign a form at the counter. In the fourth, a sticky note from a customer is pinned on the shop's chalkboard and a staff member reads it as an instruction. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-crypto

![手作りの木の箱は、ひもをほどけば中の券を入れかえられる。右は封のある金属の箱と、鍵をしまう金庫](../11-sec/img/crypto.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 手作りの木の箱は、ひもをほどけば中の券を入れかえられる。右は封のある金属の箱と、鍵をしまう金庫 |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. On the left, a homemade wooden box closed with a piece of string, and a curious person easily peeking inside and swapping a ticket inside it. On the right, a sturdy factory-made metal lockbox with a tamper-evident wax seal, a small key placed inside a second, larger locked safe, and a staff member calmly checking that the seal is unbroken. Clean, simple composition with lots of empty space, plain blocks of color, cafe back office setting. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-authz

![3つの店の部屋。受付が名札と決まりの本を見て1つの棚の鍵だけを渡す。地域の担当は点線で2つの店とだけつながる](../11-sec/img/authz.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 3つの店の部屋。受付が名札と決まりの本を見て1つの棚の鍵だけを渡す。地域の担当は点線で2つの店とだけつながる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A building with three cafe branches seen side by side as separate rooms. At the entrance, a calm receptionist checks a visitor's badge and a binder of rules before handing over a single key that only fits one room's cabinet. On one side, a person wearing a manager apron tries to open the cabinet in a different room and the drawer stays shut. Thin dotted lines connect a regional supervisor figure to two of the rooms but not the third. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-ssh

![左は古い扉と、たくさんの合鍵。右は受付で時計の付いた通行証を受け取り、1つの通路を通ってサーバーの部屋へ向かう](../11-sec/img/ssh.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 左は古い扉と、たくさんの合鍵。右は受付で時計の付いた通行証を受け取り、1つの通路を通ってサーバーの部屋へ向かう |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side, an old office door with many copies of old metal keys hanging on a hook board, one dusty key belonging to someone who has left, still able to open the door. Right side, a security desk at a single gate where a staff member receives a day pass card with a small clock symbol from a trusted issuer, then walks through one corridor to an inner server room, while a fake door off to the side is ignored. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-zt

![左は外の壁だけで中に扉がなく、入りこんだ人が金庫やサーバーへ歩いていく。右は部屋ごとに扉と確認の台があり、入りこんだ人が止められる](../11-sec/img/zt.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 左は外の壁だけで中に扉がなく、入りこんだ人が金庫やサーバーへ歩いていく。右は部屋ごとに扉と確認の台があり、入りこんだ人が止められる |
| 作った日 | 2026-12-26 |

```text
Flat vector illustration in warm muted colors (teal, coral, mustard, cream background), split into two halves. Left half, an office building drawn as a cutaway where one tall outer wall with a single guard surrounds open-plan rooms with no inner doors; a sneaky figure with a laptop who already got inside walks freely toward a safe, a filing cabinet and a server rack. Right half, the same rooms but each room is its own small locked capsule with a glass door, and in front of every door a small kiosk checks a person's badge and a laptop with a green check shield each time they try to enter; the sneaky figure is stopped at a door. Clean, friendly, educational style, simple shapes, soft shadows. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-ai

![左はお客様のメモの糸に引かれたロボットが、引き出しを開けて封筒を外の人に渡す。右はガラスの部屋で道具が少なく、引き出しは鍵付き、送り先は本人だけ](../11-sec/img/ai.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 左はお客様のメモの糸に引かれたロボットが、引き出しを開けて封筒を外の人に渡す。右はガラスの部屋で道具が少なく、引き出しは鍵付き、送り先は本人だけ |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side, a friendly round robot clerk at a cafe counter reads a pile of customer note cards; one card has a thin fishing line tied to it that leads to the robot's hand, pulling it toward an open drawer full of customer files and an envelope flying out of a window toward a hooded figure outside. Right side, the same robot sits inside a glass booth with only a few small tools on a short leash; a drawer is locked, an envelope can only go into a mailbox marked with the customer's own face icon, and a human staff member holds an approval stamp before a big lever can be pulled. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### sec-incident

![左は玄関の鍵だけを替える間に、窓や屋根の管から侵入者と封筒が出入りする。右は窓を閉め、証拠を調べ、時刻の板にカードを並べるチーム](../11-sec/img/incident.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 11-sec |
| 表している場面 | 左は玄関の鍵だけを替える間に、窓や屋根の管から侵入者と封筒が出入りする。右は窓を閉め、証拠を調べ、時刻の板にカードを並べるチーム |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. Left side, a small shop building at night where a worker proudly changes the lock on the front door, while a hooded intruder still slips in through an open side window, a back door left ajar, and a hidden pipe carrying envelopes out of the roof. Right side, the same building in the morning where a calm team works together, one person closing every window and door, one person sealing a box of papers with a tamper-proof seal and a magnifying glass nearby, and one person pinning colored cards along a horizontal line on a wall board with arrows and clock icons. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-hero

![上の部屋で、時間を測る人・ビー玉のびんの横でプラグを抜く人・手で合図する指揮役が働き、下の厨房では朝の注文をさばいている](../12-ops/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 上の部屋で、時間を測る人・ビー玉のびんの横でプラグを抜く人・手で合図する指揮役が働き、下の厨房では朝の注文をさばいている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A busy cafe kitchen at the morning rush seen from the side, with a calm operations team in the back room watching a wall of simple gauges and line charts drawn as abstract shapes, one person holding a stopwatch next to a big glass jar of marbles that is partly empty, another person gently pulling a single plug on a test machine to see what happens, and a captain-like figure with a headset coordinating with hand signals. Warm, friendly, clean composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-slo

![店長の横の大きなびんから、ひびを通ってビー玉が一気にこぼれる。上の2つの砂時計が赤く光り、寝ている人の電話だけが光る](../12-ops/img/slo.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 店長の横の大きなびんから、ひびを通ってビー玉が一気にこぼれる。上の2つの砂時計が赤く光り、寝ている人の電話だけが光る |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe manager stands beside a large glass jar labeled only with a small coffee bean icon, filled with marbles that represent allowed mistakes for the month; a few marbles are rolling out from a small crack on one side at a slow steady pace, while on the other side a sudden handful spills out quickly. Above the jar, two small hourglasses of different sizes, one large and one small, both turning red only when the marbles fall fast. On the right, a staff member sleeps peacefully at home while a quiet phone stays dark, and a second phone lights up softly only for the big spill. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-trace

![5つの持ち場を伝票が回り、それぞれが時計の印の半券を足していく。はかりの人は伝票を受け取れず首をかしげ、別の伝票を始めている](../12-ops/img/trace.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 5つの持ち場を伝票が回り、それぞれが時計の印の半券を足していく。はかりの人は伝票を受け取れず首をかしげ、別の伝票を始めている |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe kitchen arranged as a line of five small stations from left to right (counter, order desk, pantry shelf, pricing scale, cash register). A single colored ticket clipped to a tray travels along the line, and each station worker staples a small stub of the same color to it with a tiny stopwatch icon, so the ticket grows a neat chain of stubs. At the pantry station the worker hands a box to the scale station but forgets the ticket, and the scale worker starts a separate ticket of a different color, looking puzzled. At the far right, a manager unrolls the long ticket chain like a timeline with bars of different lengths, one bar much longer than the others. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-histogram

![左ほど幅の狭い木箱に小包を仕分ける人と、箱の数だけを記録する人。奥の3つのカウンターのうち1つで店員が休んでいる](../12-ops/img/histogram.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 左ほど幅の狭い木箱に小包を仕分ける人と、箱の数だけを記録する人。奥の3つのカウンターのうち1つで店員が休んでいる |
| 作った日 | 2026-12-26 |

```text
Flat illustration, wordless picture. A cafe back room where a worker sorts many small delivery parcels of different sizes into a row of open wooden crates; the crates on the left are narrow and the crates get wider and wider toward the right, like a staircase of widths. Most parcels pile up in the left crates, and only a few large parcels sit in the wide crates on the right. A second worker counts parcels by looking only at how full each crate is, holding a simple clipboard with tally marks drawn as small dots. In the background, three identical small cafe counters stand side by side, and one of them has a sleepy barista who occasionally pauses. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-load

![4人の店員のカウンターの前で、ロープで列の長さを区切り、あふれた客にカードを渡す人。右では、ロープのない店の列が扉の外まで続いている](../12-ops/img/load.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 4人の店員のカウンターの前で、ロープで列の長さを区切り、あふれた客にカードを渡す人。右では、ロープのない店の列が扉の外まで続いている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A small cafe counter with exactly four baristas working side by side. On the left, a doorway where customers arrive at a steady pace, guided by a staff member holding a metronome. A short waiting line forms with a rope barrier that only holds a limited number of people; a polite staff member at the end of the rope gently turns extra customers away with a small bow and a card. On the far right, a separate scene shows the same counter without a rope, with an extremely long line snaking out of the door and customers looking at their watches, frustrated. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-chaos

![店長が時計を手に3台のうち1台の機械を止め、店員は残りの台で注文を続ける。客は落ち着いて飲み、奥で止めるレバーの横に人が並んで見守る](../12-ops/img/chaos.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 店長が時計を手に3台のうち1台の機械を止め、店員は残りの台で注文を続ける。客は落ち着いて飲み、奥で止めるレバーの横に人が並んで見守る |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A fire drill at a cafe during calm daytime hours. A manager with a stopwatch and a clipboard calmly switches off one of three espresso machines behind the counter, while the baristas smoothly move orders to the other two machines. On the side, a small dessert display has its light turned off, and a barista simply serves coffee without dessert, still smiling. A guest at a table keeps drinking happily. A small group of staff stands behind a taped line on the floor watching carefully, one with a hand on a big friendly stop lever. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-incident

![ヘッドセットの指揮役がホワイトボードの前で指示を出し、レジを直す人・電話で客に知らせる人・時計の横で記録する人が動く。隅では2人が勝手に機械をいじる](../12-ops/img/incident-command.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | ヘッドセットの指揮役がホワイトボードの前で指示を出し、レジを直す人・電話で客に知らせる人・時計の横で記録する人が動く。隅では2人が勝手に機械をいじる |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A busy cafe kitchen during a sudden problem with the payment counter. In the center, a calm leader wearing a headset stands at a small table with a large whiteboard showing only simple drawn shapes and arrows, pointing and assigning tasks with hand gestures. One staff member works on the cash register machine, another holds a phone and speaks politely to a group of waiting guests, and a third writes steadily in a notebook with a clock beside them. In a corner, two staff members who are not following the leader frantically poke at unrelated equipment, drawn faded and small. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### ops-logcost

![左は天井までレシートの紙が積もった部屋で、困った店員が長い紙と財布を持つ。右は整った棚から虫めがねで1枚を探す店員と、シュレッダー](../12-ops/img/logcost.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 12-ops |
| 表している場面 | 左は天井までレシートの紙が積もった部屋で、困った店員が長い紙と財布を持つ。右は整った棚から虫めがねで1枚を探す店員と、シュレッダー |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Split scene of two storage rooms behind a small shop. On the left, a cramped room overflowing with endless paper receipt rolls piled to the ceiling, a worried shop worker squeezed in the corner holding a long bill, coins spilling from a small purse. On the right, a tidy room with a few neat shelves of binders, one binder glowing softly as important, a worker calmly finding a single page with a magnifying glass, and a small shredder next to a box of blacked-out strips. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-hero

![上の階で分析する人たちが、積み木の列・てんびんのコーヒー・波の線・仕分けのベルトを使い、下の階の店から光の糸が届く](../13-data/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 上の階で分析する人たちが、積み木の列・てんびんのコーヒー・波の線・仕分けのベルトを使い、下の階の店から光の糸が届く |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cozy cafe chain headquarters seen in cross-section. On the upper floor, analysts sit at a long table with tidy stacks of colored blocks arranged in neat columns, a small scale weighing two groups of coffee cups, a wave-shaped line drawn on a large blank board, and a conveyor belt carrying small parcels that are sorted into time-labeled bins shown only as colors. On the lower floor, many small cafe storefronts in a row send glowing threads of light up to the analysts. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-fast

![左は箱の山を汗をかいて探す人。右は同じ種類ごとに引き出しが縦に並ぶ棚から、2つだけ引き出す人](../13-data/img/fast.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 左は箱の山を汗をかいて探す人。右は同じ種類ごとに引き出しが縦に並ぶ棚から、2つだけ引き出す人 |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Two warehouse workers searching for the same thing. On the left, a worker digs through a huge messy pile of cardboard boxes where every box holds a jumble of different items, sweating and slow. On the right, a worker stands in front of a tall tidy shelf where items of the same kind are stored together in separate vertical drawers, each drawer group tagged only with a color stripe, and the worker pulls out just two drawers while most stay closed. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-quality

![店の裏口で、検査係が木の門で箱を確かめ、巨大な豆の箱を手で止める。ロープの奥に変な箱を置き、運ぶ帯には1つ分のすき間がある](../13-data/img/quality.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 店の裏口で、検査係が木の門で箱を確かめ、巨大な豆の箱を手で止める。ロープの奥に変な箱を置き、運ぶ帯には1つ分のすき間がある |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. The back door receiving area of a cafe. Delivery crates arrive on a short conveyor and pass through a simple wooden gate where a calm inspector with a clipboard checks each crate. Most crates pass into a neat storeroom. One crate holds a single gigantic coffee bean many times larger than normal and is stopped with a raised hand. A crate with mismatched odd items is placed on a separate side shelf behind a rope. On the conveyor there is an obvious empty gap where a crate is missing. In the background, a baker uses the clean ingredients from the storeroom. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-workflow

![夜の厨房で、持ち場どうしが色のひもでつながり、指揮役が丸と矢印の板を動かす。鍋がふきこぼれた先のひもは灰色でゆるみ、別の人は火をつけ直し、端では鐘が鳴る](../13-data/img/workflow.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 夜の厨房で、持ち場どうしが色のひもでつながり、指揮役が丸と矢印の板を動かす。鍋がふきこぼれた先のひもは灰色でゆるみ、別の人は火をつけ直し、端では鐘が鳴る |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe kitchen at night seen from above, with several cooking stations connected by colored strings showing which station waits for which. A calm coordinator stands at a big board of simple circles and arrows, moving small magnets. At one station a pot has boiled over and a cook raises a hand, and the strings leading from that station to the next stations are drawn loose and grey while those cooks wait with arms folded. At another station a cook is trying a second time to light a stove. At the far end, a small bell on a stand is still being rung by a helper. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-abtest

![客は硬貨の装置で2つの同じ扉に分かれる。分析する人は少しだけ傾いたてんびんを虫めがねで見て、日付に印の付いた暦を持つ。隅で1日目の暦を指さす人は薄い](../13-data/img/abtest.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 客は硬貨の装置で2つの同じ扉に分かれる。分析する人は少しだけ傾いたてんびんを虫めがねで見て、日付に印の付いた暦を持つ。隅で1日目の暦を指さす人は薄い |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe entrance where arriving customers are gently split by a small coin-toss device into two identical doors, each leading to a counter with a slightly different menu board drawn only as colored shapes. Behind, an analyst stands next to a large balance scale with two piles of tiny paper cups, the scale tipping only very slightly, and holds a magnifying glass and a small calendar with many days crossed out by simple strokes. A second person in the corner is impatiently pointing at the scale on the first day, drawn smaller and faded. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-timeseries

![ゆっくり上がる波打つ帯の前で、店員が3枚の色付きの透明な板をかざす。なめらかな線、くり返す小さな山、散らばる点に分けて見え、横のツリーは高い山の日を示す](../13-data/img/timeseries.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | ゆっくり上がる波打つ帯の前で、店員が3枚の色付きの透明な板をかざす。なめらかな線、くり返す小さな山、散らばる点に分けて見え、横のツリーは高い山の日を示す |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A long wavy ribbon representing daily sales flows across a cafe wall from left to right, rising slowly overall. A barista uses three transparent colored sheets, holding them up in front of the ribbon; one sheet shows only a smooth gently rising line, another shows only small repeating weekly bumps, and the third shows only scattered little dots with one deep dip. On a calendar shelf, a small festive tree marks one tall spike on the ribbon. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-stream

![ベルトで運ばれる注文の札が、時間の区切りの箱に入る。旗の棒を動かす人が通った箱のふたを閉め、線をつなぎ直した店から遅れた札が届き、別の人が閉じた箱を少し開ける](../13-data/img/stream.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | ベルトで運ばれる注文の札が、時間の区切りの箱に入る。旗の棒を動かす人が通った箱のふたを閉め、線をつなぎ直した店から遅れた札が届き、別の人が閉じた箱を少し開ける |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A conveyor belt carries small order tickets from left to right into a row of open boxes, each box standing for a short slot of time. A worker at the boxes holds a long pole with a flag that slowly moves along the boxes, and closes the lids of the boxes the flag has passed. Most tickets drop into the right box, but a small bundle of tickets arrives late from a little shop whose cable was unplugged and is now plugged back in, and one ticket falls toward an already closed box while a second worker reopens its lid a little. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### data-dashboard

![2枚の板が並ぶ。左は多くの色の小さなグラフや細かく割った円でごちゃごちゃし、前の人は困る。右は大きな3つの枠と1本だけ色の付いた棒と1本の線で、前の人はうなずく](../13-data/img/dashboard.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 13-data |
| 表している場面 | 2枚の板が並ぶ。左は多くの色の小さなグラフや細かく割った円でごちゃごちゃし、前の人は困る。右は大きな3つの枠と1本だけ色の付いた棒と1本の線で、前の人はうなずく |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Two wall boards side by side in a cafe office. The left board is crowded with many small charts in many bright colors, a pie with many thin slices, overlapping lines, and a busy person in front of it looks confused. The right board is calm, with three simple big tiles at the top, one clean horizontal bar chart where only one bar is highlighted in a single color and the rest are light grey, and one simple line with a small marker, and a person in front of it nods with understanding. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### comp-concurrency

![左の人は温まるのを待つやかんやトースターを同時に見張る。真ん中では何人かが並んで切るが、横の小さな台の人は遅い。右では2人が錠の付いた1冊のノートに同時に手を伸ばす](../01-comp/img/concurrency.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 01-comp |
| 表している場面 | 左の人は温まるのを待つやかんやトースターを同時に見張る。真ん中では何人かが並んで切るが、横の小さな台の人は遅い。右では2人が錠の付いた1冊のノートに同時に手を伸ばす |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe kitchen seen from the side. On the left, one cook juggles several kettles and toasters that are all heating at the same time, glancing at each while waiting. In the middle, four cooks chop vegetables side by side at four separate cutting boards, but two of the cooks are slower and smaller, standing at a narrow side table. On the right, two cooks both reach for the same single notebook on a hook at the same moment, and a small padlock hangs next to it. Clean, simple composition with lots of empty space, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### os-systemd

![夜の事務室で、懐中時計を持つ世話係のロボットが、月の時計の横に立つ。ひもの先の働き手は、柵とメーターとベルの付いたガラスの箱の中で書類を運ぶ](../02-os/img/systemd.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 夜の事務室で、懐中時計を持つ世話係のロボットが、月の時計の横に立つ。ひもの先の働き手は、柵とメーターとベルの付いたガラスの箱の中で書類を運ぶ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A night scene inside a small cafe back office. A friendly caretaker robot with a pocket watch stands beside a large wall clock showing the moon, holding a leash attached to a small worker character who carries a box of papers. The worker walks inside a clear glass booth with a fence around it, a small meter on the side of the booth, and a little bell on top that can ring for help. Outside the booth, shelves with locked drawers. Calm dark blue night colors with warm lamp light, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### os-perms

![引き出しの多い共有の棚の前で、人々が形の違う鍵を持つ。3人は真ん中の大きな引き出しの鍵をそろって持ち、横の錠付きの引き出しの前には管理人が立つ](../02-os/img/perms.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 引き出しの多い共有の棚の前で、人々が形の違う鍵を持つ。3人は真ん中の大きな引き出しの鍵をそろって持ち、横の錠付きの引き出しの前には管理人が立つ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A shared office cabinet with many drawers seen from the front. Several people stand around it holding different shaped keys; one person's key opens only one small drawer, a group of three people share a matching set of keys for a big middle drawer, a stamp on the cabinet makes every new folder placed inside take the same color as the cabinet, and one drawer has a small lock that lets each person remove only their own folders. To the side, a building manager holds a small card that lists only a couple of allowed tasks instead of a giant master key. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### os-shell-python

![左では管でつないだ小さな道具が紙の帯を次々に渡すが、破れた帯で詰まる。右では作業台の人が同じ帯を落ち着いて仕分ける](../02-os/img/shell-python.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 02-os |
| 表している場面 | 左では管でつないだ小さな道具が紙の帯を次々に渡すが、破れた帯で詰まる。右では作業台の人が同じ帯を落ち着いて仕分ける |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A workshop bench with a long stack of paper strips flowing in from the left. On the left half, a row of small simple hand tools connected by pipes passes the strips quickly from one tool to the next, but one strip with a torn edge jams a tool and a strip with a gap in it is cut in two. On the right half, a calm worker at a sturdy workbench with labeled drawers and a notebook sorts the same strips carefully, setting a torn strip aside in a small tray. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-components

![作業台の上で、くぼみの形が合う木の札だけがメニューの板にはまる。形の違う札は人が止め、奥では色の札を付けた品が順番を変えて流れる](../06-web/img/components.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | 作業台の上で、くぼみの形が合う木の札だけがメニューの板にはまる。形の違う札は人が止め、奥では色の札を付けた品が順番を変えて流れる |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe menu board being assembled from interchangeable wooden tiles on a workbench. Each tile fits into the board only through a matching notch shape, like puzzle pieces, and one tile with the wrong notch shape is held back by a small gatekeeper figure before it reaches the board. In the background, a row of tiles slides smoothly into a new order, each tile carrying a small colored tag that travels with it. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### web-e2e-a11y

![ヘッドホンの人が、音を出すボタンを手がかりにカウンターの操作をする。横では、時計を持つロボットが扉の開くのを待ち、別のロボットは早く押そうとしている](../06-web/img/e2e-a11y.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 06-web |
| 表している場面 | ヘッドホンの人が、音を出すボタンを手がかりにカウンターの操作をする。横では、時計を持つロボットが扉の開くのを待ち、別のロボットは早く押そうとしている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A small cafe counter seen from the side. On the left, a person with closed eyes and headphones reaches the counter guided only by sound waves coming from clearly shaped buttons, while one decorative painted button on the wall gives off no sound at all. On the right, a friendly robot tester waits patiently with a stopwatch until a door finishes opening before pressing a large round button, while a second robot behind it presses too early and bumps into the still closing door. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-hero

![ガラス張りの作業場で、ロボットの助手が引き出しから道具を1つずつ取る。周りでは、人が記録を取り、虫めがねで見て、柵を整えている](../15-aidev/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | ガラス張りの作業場で、ロボットの助手が引き出しから道具を1つずつ取る。周りでは、人が記録を取り、虫めがねで見て、柵を整えている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A glass-walled workshop seen from outside. Inside, a friendly robot assistant works at a desk with a row of labeled-free tool drawers, picking one tool at a time, while small engineers stand around the glass watching every move, one holding a clipboard, one holding a magnifying glass, one adjusting a safety railing around the desk. Soft warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-agent

![厨房の受け渡し口で、料理長が頼みのカードを書いて渡し、助手が道具を使って結果を返す。料理長の横には、古いカードと結果が積み重なっていく](../15-aidev/img/agent.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | 厨房の受け渡し口で、料理長が頼みのカードを書いて渡し、助手が道具を使って結果を返す。料理長の横には、古いカードと結果が積み重なっていく |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe kitchen pass-through window. On one side, a thoughtful head chef who never touches the stove writes short request cards and slides them through the window. On the other side, a kitchen helper takes each card, uses the matching tool such as a ladle, a scale or a thermometer, and slides back a small tray with the result. A growing stack of old cards and trays piles up beside the chef. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-observe

![ロボットの助手が作業台で道具を1つずつ使う。横の記録機が色の帯を紙に印刷し、人がコーヒーを飲みながら赤い印を指さす](../15-aidev/img/observe.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | ロボットの助手が作業台で道具を1つずつ使う。横の記録機が色の帯を紙に印刷し、人がコーヒーを飲みながら赤い印を指さす |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A friendly robot helper works at a cafe workbench, picking up tools one by one. Beside the bench stands a small black box recorder on a pedestal, quietly printing a long paper ribbon with simple colored blocks, one block for each tool the robot uses, one block tinted red. A person sits nearby calmly reading the ribbon with a cup of coffee, pointing at the red block. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-mcp

![ロボットが決まった形のコンセントに線をつなぎ、店の人から商品の札を受け取る。店の人は手前の棚の品だけを渡し、奥の鍵のかかった棚は閉じたまま](../15-aidev/img/mcp.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | ロボットが決まった形のコンセントに線をつなぎ、店の人から商品の札を受け取る。店の人は手前の棚の品だけを渡し、奥の鍵のかかった棚は閉じたまま |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe storeroom with shelves of coffee bags and cups seen behind a small service window with a standard round socket on the counter. A friendly robot assistant outside plugs a cable with a matching universal plug into the socket and receives a neat card with simple drawings of items. Behind the window a careful clerk hands over only items from the front shelves, while a locked cabinet in the back stays closed. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-guard

![ロボットがほうきを持って奥の金庫へ向かう。手前に柵、番犬、ガラスの壁が並び、書類を持った人が、こぼれた床を指して掃除する場所を教える](../15-aidev/img/guard.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | ロボットがほうきを持って奥の金庫へ向かう。手前に柵、番犬、ガラスの壁が並び、書類を持った人が、こぼれた床を指して掃除する場所を教える |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A friendly robot helper walks toward a heavy vault door at the back of a cafe storeroom, holding a mop. Between the robot and the vault stand three different safeguards in a row, a low gate with a person checking a clipboard, a guard dog sitting alert, and a clear glass wall around the vault. The robot is calmly stopped at the first gate while the person points to the safe mopping area to the side. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-subagent

![まとめ役のロボットが短いメモだけを受け取り、まわりの4体の助手は、それぞれ紙の山を虫めがねで読む。1体はメモを元の紙と見比べている](../15-aidev/img/subagent.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | まとめ役のロボットが短いメモだけを受け取り、まわりの4体の助手は、それぞれ紙の山を虫めがねで読む。1体はメモを元の紙と見比べている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. In a cafe back office, a calm manager robot sits at a tidy small desk holding only a few short note cards. Around it, four small helper robots each work at their own separate table buried in tall stacks of paper rolls, reading with magnifying glasses. One helper hands a short note card to the manager, while a second helper beside the manager holds up a magnifying glass to compare the card with an original paper roll. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-team

![店長が、カウンターの前で並ぶ店員へ同じ中身の道具箱を1つずつ渡す。箱には小さな番犬の人形も入っている。上には鍵のかかった決まりの板がある](../15-aidev/img/team.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | 店長が、カウンターの前で並ぶ店員へ同じ中身の道具箱を1つずつ渡す。箱には小さな番犬の人形も入っている。上には鍵のかかった決まりの板がある |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe team kitchen where a manager hands identical neat toolboxes to several baristas lined up at a counter. Each toolbox contains the same small set of tools and a little guard dog figurine. Above the counter hangs one large calm rulebook board shown only as plain colored stripes, with a lock on its frame, and each barista also has a small personal sticky note on their own station. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-verify

![ロボットが両手の親指を立てる横で、人がスポイトと温度計で5つのカップを1つずつ確かめ、赤い旗と緑の葉を立てていく](../15-aidev/img/verify.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | ロボットが両手の親指を立てる横で、人がスポイトと温度計で5つのカップを1つずつ確かめ、赤い旗と緑の葉を立てていく |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe quality check table where five identical looking coffee cups made by a robot barista are lined up. A careful person tests each cup with a small dropper and a thermometer against a recipe card shown only as plain colored stripes, and three cups get a small red flag while two get a green leaf. In the background, the robot proudly holds its own thumbs up, which the person politely ignores. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### aidev-bigfeature

![店の人たちとロボットが、川に木の橋を1枚ずつかけていく。できた手前には小さな門があり、客が少しずつ渡る。奥はまだ作っている途中で、計画の図が立ててある](../15-aidev/img/bigfeature.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 15-aidev |
| 表している場面 | 店の人たちとロボットが、川に木の橋を1枚ずつかけていく。できた手前には小さな門があり、客が少しずつ渡る。奥はまだ作っている途中で、計画の図が立ててある |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe team builds a long wooden bridge across a small river, plank by plank, together with a friendly robot helper. The finished planks near the shore already carry a few customers walking carefully behind a small gate that opens only for a few people at a time, while the far end of the bridge is still under construction with a neat stack of numbered-free planks and a simple pinned plan drawing made of plain shapes. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-hero

![大きな机に、カフェの町の模型がある。人たちがストップウォッチやてんびんを持ち、橋や門を置いて、道や倉庫や人の列を整えている。ロボットの助手が模型を指さしている](../16-arch/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 大きな机に、カフェの町の模型がある。人たちがストップウォッチやてんびんを持ち、橋や門を置いて、道や倉庫や人の列を整えている。ロボットの助手が模型を指さしている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A small team of architects and engineers stands around a large table with a miniature model of a busy cafe district, with tiny roads, small warehouses, delivery paths and little queues of people. One person places a small bridge, another adjusts a tiny traffic gate, another holds a stopwatch and a balance scale, and a friendly robot helper points at the model. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-nfr

![昼のいちばん混む瞬間に、客が一度に店へ流れこむ。店主と技術者はストップウォッチと、1か所だけ鋭くとがった線の図を持ち、レジには人が多めに待っている。奥には、静かな朝の店が薄く描かれている](../16-arch/img/nfr.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 昼のいちばん混む瞬間に、客が一度に店へ流れこむ。店主と技術者はストップウォッチと、1か所だけ鋭くとがった線の図を持ち、レジには人が多めに待っている。奥には、静かな朝の店が薄く描かれている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe owner and an engineer stand in front of a bakery counter at the busiest moment of lunch, when a sudden crowd pours in through the door all at once. The engineer holds a stopwatch and a clipboard with a simple wavy line chart that has one very sharp spike, while behind the counter extra staff are ready at extra registers. On a quiet side, a calm morning scene with only one customer is shown faded for contrast. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-cache

![カフェで、すぐ取れる棚が空になった瞬間、客が奥の台所の1つの戸へ一度に押しよせて詰まっている。右では、店の人が1人だけ台所へ向かい、客は少し前に作ったサンドイッチを食べて待っている](../16-arch/img/cache.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | カフェで、すぐ取れる棚が空になった瞬間、客が奥の台所の1つの戸へ一度に押しよせて詰まっている。右では、店の人が1人だけ台所へ向かい、客は少し前に作ったサンドイッチを食べて待っている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Inside a cafe, a small display shelf near the counter holds ready-made sandwiches for quick grabbing, while a large kitchen in the back makes food slowly. At one moment the shelf becomes empty and a huge crowd of customers all rush toward the single kitchen door at once, jamming it. In a second smaller panel on the right, one calm staff member alone walks to the kitchen while the crowd waits happily, each given a slightly older but still good sandwich from a side tray. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-queue

![ベルトコンベアで流れてくる注文の札を、料理人たちが並んで処理している。破れた札は別の皿に分けられ、店の人が虫めがねで調べている。窓の外では、配達の人たちが少しずつ違う時刻に戻ってくる](../16-arch/img/queue.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | ベルトコンベアで流れてくる注文の札を、料理人たちが並んで処理している。破れた札は別の皿に分けられ、店の人が虫めがねで調べている。窓の外では、配達の人たちが少しずつ違う時刻に戻ってくる |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe kitchen with a long conveyor of order tickets shaped as plain colored cards with simple cup icons, flowing to four cooks working in parallel. Cards of the same color are kept in their own lane so they stay in sequence. One crumpled broken card is set aside into a small separate tray at the end, where a staff member examines it with a magnifying glass. A few waiting delivery riders outside the window come back at different moments rather than all at once. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-saga

![注文の窓口、倉庫の棚、レジ、配達の自転車の4つの小屋が道でつながっている。最後の小屋で箱が倒れ、店の人が道を戻って客にお金を返している。道の途中には、手順を書き残すノートが開いている](../16-arch/img/saga.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 注文の窓口、倉庫の棚、レジ、配達の自転車の4つの小屋が道でつながっている。最後の小屋で箱が倒れ、店の人が道を戻って客にお金を返している。道の途中には、手順を書き残すノートが開いている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A row of four small cafe service booths connected by a path, a order booth, a storage room with shelves, a cashier with a coin tray, and a delivery bicycle stand. A staff member with a clipboard walks along the path guiding the steps. At the last booth something has failed, shown by a toppled empty box, so the staff member walks back along the path, returning coins to a smiling customer and putting a reserved cake back on the shelf, in reverse order. A thick notebook lies open on a small table, recording every step. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-clock

![3つの店がはなれて建ち、壁の時計の針が少しずつずれている。2つの店をつなぐ線が切れている。2つの店で同時に、客が最後の1袋のコーヒーを掲げ、店の人が驚いている](../16-arch/img/clock.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 3つの店がはなれて建ち、壁の時計の針が少しずつずれている。2つの店をつなぐ線が切れている。2つの店で同時に、客が最後の1袋のコーヒーを掲げ、店の人が驚いている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Three small cafe shops stand apart on a map-like ground, each with a wall clock showing slightly different hand positions. Between two shops a telephone wire is cut and dangling, so one shop is isolated. In two shops at the same moment, two different customers each happily hold up the very last special coffee bag, while staff in both shops look surprised. A small paper notebook in each shop has simple tally marks made of plain lines. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-raft

![丸い机で店長たちが同じ帳面を開き、冠をかぶった1人が読み上げ、ほかの人が書き写している。空いた椅子には前のリーダーの冠が残り、何人かが手を挙げて投票している。机には大きさの少し違う砂時計が並ぶ](../16-arch/img/raft.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 丸い机で店長たちが同じ帳面を開き、冠をかぶった1人が読み上げ、ほかの人が書き写している。空いた椅子には前のリーダーの冠が残り、何人かが手を挙げて投票している。机には大きさの少し違う砂時計が並ぶ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Five cafe managers sit around a round table, each with an identical thick ledger book open in front of them. One manager wearing a small crown-shaped hat reads entries aloud while the others copy them into their own ledgers. One empty chair has an abandoned crown hat on it, showing a previous leader who left, and the others are raising hands to vote for a new leader. Small sand timers of slightly different sizes stand in front of each person. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-ratelimit

![カウンターの前で客が注文票の高い山を押している。入口ではトークンの瓶を持った人が手のひらを上げて止め、その外で客が1枚ずつ注文票を持って並んでいる](../16-arch/img/ratelimit.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | カウンターの前で客が注文票の高い山を押している。入口ではトークンの瓶を持った人が手のひらを上げて止め、その外で客が1枚ずつ注文票を持って並んでいる |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe counter where one barista serves customers. At the entrance stands a friendly doorkeeper with a small jar of round tokens, handing one token to each person who enters. One customer is frantically pushing a huge stack of paper order slips toward the door, but the doorkeeper gently holds up a hand to stop the extra slips, while other ordinary customers each with one slip walk in calmly and wait in a short tidy line. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-shard

![丸い机の縁に色の違う印が不規則に並び、店員たちがかごでカードを受けている。左から新しい人がカードの束を持って加わり、右手前のかごにはカードが集まってあふれそう](../16-arch/img/shard.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 丸い机の縁に色の違う印が不規則に並び、店員たちがかごでカードを受けている。左から新しい人がカードの束を持って加わり、右手前のかごにはカードが集まってあふれそう |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A large round wooden lazy-susan table seen from above at an angle, with colorful small markers placed at uneven spots around its rim, each marker in one of five colors. Five cafe staff stand around it, each in a matching color apron, catching small recipe cards that slide off the edge into their baskets. A new fifth staff member is just stepping in and placing new markers of their color between the existing ones. One basket overflows with cards because many people are throwing the same popular card toward it. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### arch-design

![4人が机に設計図を並べ、真ん中に天秤がある。赤いリボンの付いた図が机の下に落ちている。右の人は厚い帳面に書きとめ、後ろの棚には古い帳面が並ぶ](../16-arch/img/design.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 16-arch |
| 表している場面 | 4人が机に設計図を並べ、真ん中に天秤がある。赤いリボンの付いた図が机の下に落ちている。右の人は厚い帳面に書きとめ、後ろの棚には古い帳面が並ぶ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A small cafe team of four sits at a long table covered with five different hand-drawn blueprint sheets showing simple boxes and arrows. In the middle stands a large old-fashioned balance scale with small weights. Three of the blueprints have been gently set aside with soft red ribbons, while two remain in front of the scale being weighed. One person writes in a thick bound notebook to keep a record, and older notebooks are stacked neatly on a shelf behind them. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-hero

![スマートフォンを持った客が店の前に長く並び、店の中では人とロボットの助手がストップウォッチやグラフの画面を見ながら働いている。棚にはコーヒーの袋が並ぶ](../17-cap/img/hero.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | スマートフォンを持った客が店の前に長く並び、店の中では人とロボットの助手がストップウォッチやグラフの画面を見ながら働いている。棚にはコーヒーの袋が並ぶ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A festive cafe street on a special sale day morning, with a long but orderly line of happy customers holding smartphones in front of a cozy cafe decorated with simple paper garlands. Inside the large window, a small team works together at a big control desk with simple screen shapes showing plain line graphs, one person holding a stopwatch, another checking a clipboard, and a friendly small robot assistant helping. Coffee bags are stacked on a shelf. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-design

![ハートで囲んだ日のあるカレンダーを指さし、電卓を持つ人と、チェックの付いたカードを掲げる人がいる。机にはコーヒーの袋、砂時計、四角と矢印でスマートフォンにつながる図がある](../17-cap/img/design.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | ハートで囲んだ日のあるカレンダーを指さし、電卓を持つ人と、チェックの付いたカードを掲げる人がいる。机にはコーヒーの袋、砂時計、四角と矢印でスマートフォンにつながる図がある |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cafe team gathers around a large wall calendar with one day circled by a big hand-drawn heart shape. On the table in front of them are a stack of coffee bags, a calculator, a small hourglass, and a large sheet of paper showing a simple diagram of three boxes connected by arrows to a smartphone. One person points at the diagram, another counts on a calculator, and a third holds a simple promise card with a checkmark drawn on it. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-orders

![多くの人が一斉に手を伸ばし、棚には最後の3袋がある。店の人は柵の内側で1枚ずつ券を渡し、横のポストには券の写しが入っている](../17-cap/img/orders.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 多くの人が一斉に手を伸ばし、棚には最後の3袋がある。店の人は柵の内側で1枚ずつ券を渡し、横のポストには券の写しが入っている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Many hands reach at once toward a single small shelf holding the last few coffee bags. In front of the shelf stands a calm cafe clerk with a single narrow gate, letting exactly one hand through at a time, and handing each buyer a small paper ticket stub torn from a numbered-looking roll without visible numbers. Beside the clerk is a mailbox where a copy of each ticket is dropped at the same moment. One customer holds up two identical ticket stubs looking puzzled, and the clerk gently shows they are the same single ticket. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-perf

![左では鍵を持った店員が入口で長電話をし、外に長い列ができている。右では店員がすぐ入り、列は短い。上でストップウォッチの人が測っている](../17-cap/img/perf.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 左では鍵を持った店員が入口で長電話をし、外に長い列ができている。右では店員がすぐ入り、列は短い。上でストップウォッチの人が測っている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Left half, a small cafe storeroom with a single door. A clerk stands inside the doorway holding the only key and talking on a long phone call, while a long line of other clerks with order slips waits outside, looking at their watches. Right half, the same storeroom; a clerk finishes a phone call in the hallway first, then steps into the storeroom briefly, and the line beside it is short and moving. Above both scenes, a person with a stopwatch stands on a small ladder, observing at a steady pace and ticking marks on a clipboard without text. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-chaos

![左では大勢が、煙を出す機械へ一斉に群がっている。右では落ち着いた店員がレバーを下ろして砂時計を持ち、鳥が様子を見に飛び、箱に封筒が待っている](../17-cap/img/chaos.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 左では大勢が、煙を出す機械へ一斉に群がっている。右では落ち着いた店員がレバーを下ろして砂時計を持ち、鳥が様子を見に飛び、箱に封筒が待っている |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. Left half, a crowd of cafe clerks frantically pressing buttons on a single old telephone at once, while a plain unmarked gray box-shaped machine in the background smokes and shakes, overwhelmed (no booth, no crown, no emblem, no lettering on it). Right half, a calm clerk has pulled a big lever switch on the wall down to the off position and holds a small hourglass; a single carrier pigeon flies toward the distant machine to check if it has recovered. Beside the calm clerk, a sturdy wooden box holds a neat stack of envelopes waiting to be delivered later. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-guard

![入口で店員が会員証と顔を見比べ、棚では他人の箱を自分の鍵で開けようとする人がいる。机では記録を書き、窓の前で守る人が立つ](../17-cap/img/guard.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 入口で店員が会員証と顔を見比べ、棚では他人の箱を自分の鍵で開けようとする人がいる。机では記録を書き、窓の前で守る人が立つ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A cutaway view of a small cafe back office. At the entrance, a clerk compares a visitor's membership card with the visitor's face. Inside, a wall of small lockers; a mischievous person tries to open a locker that is not theirs with their own key, and it does not open. In a corner, a staff member writes neatly in a ledger book each time a customer uses stamps. Near a narrow back window, a calm guard blocks someone trying to push a long ladder through toward a locked storeroom. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-ai

![引き出しの棚から店員がカードを出して1行を指し、横では虫めがねの店員が怪しい付せんをはがして捨てている。壁には採点の表がある](../17-cap/img/ai.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 引き出しの棚から店員がカードを出して1行を指し、横では虫めがねの店員が怪しい付せんをはがして捨てている。壁には採点の表がある |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. A friendly cafe information desk. Behind it, a large wooden card catalog cabinet of index cards; one clerk pulls out a matching card and points to a single highlighted line on it while answering a customer. Nearby, a second clerk with a magnifying glass peels a suspicious sticky note off one index card before it reaches the desk and drops the note into a small bin. On the wall, a simple board with rows of plain check marks and cross marks used to grade answers. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers anywhere in the image.
```

### cap-ops

![戸口では店員が台車を止めている。横の板には緑のランプが並び、1つだけ黄色く光る。右では3人がお茶を飲む。壁のグラフの下には付せんが並ぶ](../17-cap/img/ops.webp)

| 項目 | 内容 |
|---|---|
| 使っている章 | 17-cap |
| 表している場面 | 戸口では店員が台車を止めている。横の板には緑のランプが並び、1つだけ黄色く光る。右では3人がお茶を飲む。壁のグラフの下には付せんが並ぶ |
| 作った日 | 2026-12-27 |

```text
Flat illustration, wordless picture. One continuous scene in a cozy cafe back room, no panels and no captions. On the left, a staff member stands at the door holding up one hand to pause a delivery cart, while a colleague checks a tall board of plain round lamps, most glowing green and one glowing amber. On the right, three staff members sit calmly around a table with coffee cups, looking at a simple wall chart of a single line that dips sharply for a moment and then recovers, and they stick plain blank paper notes under the chart; nobody is pointing at anyone. Warm muted colors, clean simple composition, plain blocks of color. Absolutely no signs, no letters, no words, no numbers, no titles anywhere in the image.
```
