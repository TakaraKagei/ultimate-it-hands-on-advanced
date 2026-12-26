"""表示の速さを、自分のブラウザで測るための練習用サイト。

    python3 tools/site.py 8800            # 実験室なら docker run に -p 8800:8800 を付ける

ブラウザで http://localhost:8800/ を開く。URL の ? のあとで、遅さや作りを変えられる（組み合わせてよい）：

  css=1500        CSS の返事を 1500 ミリ秒遅らせる（head の中、描画を止める）
  js=blocking     head の script の読み方：blocking（属性なし）・defer・async。js_delay=1000 で遅らせる
  img=2000        いちばん大きい画像（メニューの写真）を 2000 ミリ秒遅らせる
  size=no         画像に width と height を書かない
  banner=1200     1200 ミリ秒後に、ページの上へお知らせの帯を差しこむ（場所を取っておかない）
  reserve=yes     お知らせの帯の場所を、先に取っておく
  click=300       「注文する」ボタンの処理で、300 ミリ秒ほど手を離さない
  preload=yes     画像を <link rel="preload"> で先に読み始める

ページの右下に、測った値（FCP・LCP・CLS・いちばん長い操作）が出る。
GET /log で、ページが送ってきた測定値を JSON で返す。
"""

import json
import random
import struct
import sys
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LOG = []

MEASURE = r"""
<div id="vitals" style="position:fixed;right:8px;bottom:8px;background:#fff;border:1px solid #888;
 padding:6px 10px;font:12px monospace;z-index:9;white-space:pre">測っています…</div>
<script>
(() => {
  const v = {fcp: null, lcp: null, lcp_el: null, cls: 0, inp: 0, shifts: []};
  window.__vitals = v;
  let win = [], best = 0;
  const show = () => {
    document.getElementById('vitals').textContent =
      `FCP ${v.fcp ?? '-'} ms\nLCP ${v.lcp ?? '-'} ms (${v.lcp_el ?? '-'})\nCLS ${v.cls.toFixed(3)}\n操作 ${v.inp} ms`;
  };
  new PerformanceObserver(l => l.getEntries().forEach(e => {
    if (e.name === 'first-contentful-paint') v.fcp = Math.round(e.startTime); show();
  })).observe({type: 'paint', buffered: true});
  new PerformanceObserver(l => l.getEntries().forEach(e => {
    v.lcp = Math.round(e.startTime); v.lcp_el = e.element ? e.element.tagName.toLowerCase() : '?'; show();
  })).observe({type: 'largest-contentful-paint', buffered: true});
  new PerformanceObserver(l => l.getEntries().forEach(e => {
    v.shifts.push([Math.round(e.startTime), +e.value.toFixed(4), e.hadRecentInput]);
    if (e.hadRecentInput) return;
    const last = win[win.length - 1];
    if (win.length && (e.startTime - last.startTime >= 1000 || e.startTime - win[0].startTime >= 5000)) win = [];
    win.push(e);
    best = Math.max(best, win.reduce((s, x) => s + x.value, 0));
    v.cls = best; show();
  })).observe({type: 'layout-shift', buffered: true});
  new PerformanceObserver(l => l.getEntries().forEach(e => {
    if (e.interactionId) { v.inp = Math.max(v.inp, Math.round(e.duration)); show(); }
  })).observe({type: 'event', buffered: true, durationThreshold: 16});
  addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') navigator.sendBeacon('/log', JSON.stringify({q: location.search, ...v}));
  });
  window.__send = () => fetch('/log', {method: 'POST', body: JSON.stringify({q: location.search, ...v})});
})();
</script>
"""


def page(q):
    g = lambda k, d="": q.get(k, [d])[0]  # noqa: E731
    js = g("js", "defer")
    attr = {"blocking": "", "defer": " defer", "async": " async"}.get(js, " defer")
    size = '' if g("size") == "no" else ' width="1200" height="675"'
    pre = f'<link rel="preload" as="image" href="/hero.png?delay={g("img", "0")}">' if g("preload") == "yes" else ""
    script = "" if js == "none" else (f'<script src="/app.js?delay={g("js_delay", "0")}&banner={g("banner", "0")}'
                                       f'&click={g("click", "0")}"{attr}></script>')
    reserve = '<div id="slot" style="min-height:180px"></div>' if g("reserve") == "yes" else '<div id="slot"></div>'
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>カフェのメニュー</title>
{pre}
<link rel="stylesheet" href="/style.css?delay={g('css', '0')}">
{script}
</head><body>
{reserve}
<h1>今日のおすすめ</h1>
<img src="/hero.png?delay={g('img', '0')}" alt="季節のタルト"{size}>
<p class="lead">季節のくだものをのせたタルトです。焼きたてを、店でどうぞ。</p>
<button id="order">注文する</button>
<ul><li>ブレンドコーヒー 450円</li><li>カフェラテ 520円</li><li>季節のタルト 680円</li></ul>
{MEASURE}
</body></html>"""


CSS = """body{font-family:sans-serif;margin:0 auto;max-width:900px;padding:16px;line-height:1.7}
img{max-width:100%;height:auto;display:block;border-radius:8px}
h1{font-size:28px}.lead{font-size:18px}#slot>div{box-sizing:border-box;background:#fde7d4;padding:16px;font-weight:bold}
button{font-size:18px;padding:8px 20px}"""


def app_js(q):
    banner, click = int(q.get("banner", ["0"])[0]), int(q.get("click", ["0"])[0])
    return f"""
(function () {{
  function ready(f) {{ document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', f) : f(); }}
  ready(function () {{
    if ({banner} > 0) setTimeout(function () {{
      var d = document.createElement('div');
      d.style.height = '180px';
      d.textContent = 'お知らせ：今週はタルトが10%引き';
      document.getElementById('slot').appendChild(d);
    }}, {banner});
    document.getElementById('order').addEventListener('click', function () {{
      var end = performance.now() + {click};
      while (performance.now() < end) {{}}
      this.textContent = '注文しました';
    }});
  }});
}})();
"""


def make_photo(w=1200, h=675, seed=1):
    """写真のかわり：色の変化と細かいざらつきのある PNG を作る（標準ライブラリだけ）。"""
    rng = random.Random(seed)
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            d = ((x - 600) ** 2 + (y - 360) ** 2) ** 0.5
            base = (233, 184, 114) if d < 230 else (246, 234, 216)
            n = rng.randrange(24)
            rows += bytes((min(255, base[0] - n), min(255, base[1] - n), min(255, base[2] - n)))

    def chunk(t, data):
        return struct.pack(">I", len(data)) + t + data + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b""))


PHOTO = make_photo()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype, status=200):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        time.sleep(int(q.get("delay", ["0"])[0]) / 1000)
        if u.path == "/":
            self.send(page(q), "text/html; charset=utf-8")
        elif u.path == "/style.css":
            self.send(CSS, "text/css; charset=utf-8")
        elif u.path == "/app.js":
            self.send(app_js(q), "text/javascript; charset=utf-8")
        elif u.path == "/hero.png":
            self.send(PHOTO, "image/png")
        elif u.path == "/log":
            self.send(json.dumps(LOG, ensure_ascii=False, indent=1), "application/json; charset=utf-8")
        else:
            self.send("not found", "text/plain", 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        try:
            LOG.append(json.loads(self.rfile.read(n)))
        except ValueError:
            pass
        self.send("ok", "text/plain")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8800
    print(f"http://localhost:{port}/ を開いてください（止めるときは Ctrl+C）", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
