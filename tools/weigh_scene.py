#!/usr/bin/env python3
"""Weigh a backdrop scene the way the desktop app does, in headless Chrome.

The app plays a moving backdrop only when it is ONE Svg. While it plays, every 0-200 ms it
draws the picture twice into a 64x40 canvas and times each draw (d1, d2). It scores the
sample as d = max(min(2*min(d1, d2), d1 + d2/3), d1/3): over 6 ms adds 1, else takes 2 away.
Every 3 seconds, if the score is 3 or more, the scene is held still for good.

Usage: python3 -I tools/weigh_scene.py [scene.js or .svg] [--seconds 20] [--size 1600x1000]
Prints the median draw time, the share of slow samples and whether the app would hold it still.
"""
import http.server, json, os, re, shutil, socketserver, subprocess, sys, tempfile, threading

args = sys.argv[1:]
path = "hooks/scene.js"
seconds, size, export, sheet = 20, "1600x1000", "SCENE", 1
i = 0
while i < len(args):
    if args[i] == "--seconds":
        seconds = float(args[i + 1]); i += 2
    elif args[i] == "--size":
        size = args[i + 1]; i += 2
    elif args[i] == "--no-sheet":
        sheet = 0; i += 1
    elif args[i] == "--export":
        export = args[i + 1]; i += 2
    else:
        path = args[i]; i += 1
W, H = (int(v) for v in size.split("x"))

src = open(path).read()
if path.endswith(".js"):
    m = re.search(r"export const " + export + r" = (\".*?\")\n", src, re.S)
    markup = json.loads(m.group(1))
else:
    markup = src

PAGE = r"""<!doctype html><html><body style="margin:0;background:#000">
<script>
const W = %(W)d, H = %(H)d, SECONDS = %(S)f, SHEET = %(SH)d;
// As the app does: size the root to the box, and give the root perspective:1px.
function prepare(markup) {
  const doc = new DOMParser().parseFromString(markup, 'image/svg+xml');
  const r = doc.documentElement;
  r.setAttribute('width', W); r.setAttribute('height', H);
  for (const s of r.querySelectorAll('style')) s.textContent = '@layer{:root{width:' + W + 'px!important;height:' + H + 'px!important}}' + s.textContent;
  if (!r.hasAttribute('style')) r.setAttribute('style', 'perspective:1px;');
  return new XMLSerializer().serializeToString(r);
}
function Ln(img, ctx) {
  const t0 = performance.now();
  ctx.scale(64 / img.naturalWidth, 40 / img.naturalHeight); ctx.drawImage(img, 0, 0); ctx.resetTransform();
  ctx.getImageData(0, 0, 64, 40);
  return performance.now() - t0;
}
(async () => {
  const markup = await (await fetch('/markup')).text();
  const img = new Image();
  img.style.cssText = 'position:absolute;inset:0;width:100%%;height:100%%;opacity:0';
  img.src = 'data:image/svg+xml;charset=utf-8;play=' + Math.random() + ',' + encodeURIComponent(prepare(markup));
  document.body.append(img);
  await img.decode();
  const small = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const sheet = new OffscreenCanvas(W, H).getContext('2d', { alpha: false });
  const samples = [], windows = [], sheets = [];
  let te = NaN, next = 0, G = 0, heldAt = null, start = performance.now(), lastSheet = 0;
  function frame(r) {
    if (!te) te = next = r + 100;
    if (r >= next) {
      next = performance.now() + 200 * Math.random();
      const d1 = Ln(img, small), d2 = Ln(img, small);
      const c = Math.min(d1, d2), x = Math.min(c * 2, d1 + d2 / 3), d = Math.max(x, d1 / 3);
      G += d > 6 ? 1 : -2;
      samples.push([r - start, d1, d2, d]);
      if (!(r - te < 3000 || Math.abs(G) < 3)) {
        windows.push([r - start, G]);
        if (G > 0 && heldAt === null) heldAt = r - start;
        te = r; G = 0;
      }
    }
    // The app also copies each frame at full size for its flash check: time that copy too.
    if (SHEET && r - lastSheet > 12) {
      lastSheet = r;
      const t0 = performance.now();
      sheet.drawImage(img, 0, 0);
      sheet.getImageData(0, 0, 1, 1);
      sheets.push(performance.now() - t0);
    }
    if (r - start < SECONDS * 1000) requestAnimationFrame(frame);
    else fetch('/result', { method: 'POST', body: JSON.stringify({ samples, windows, heldAt, sheets }) });
  }
  requestAnimationFrame(frame);
})();
</script></body></html>"""

result = {}
done = threading.Event()


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = (PAGE % {"W": W, "H": H, "S": seconds, "SH": sheet}).encode() if self.path == "/" else markup.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html" if self.path == "/" else "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers["Content-Length"])
        result.update(json.loads(self.rfile.read(n)))
        self.send_response(200)
        self.end_headers()
        done.set()


server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
profile = tempfile.mkdtemp(prefix="weigh-")
chrome = subprocess.Popen(
    ["google-chrome", "--headless=new", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
     f"--user-data-dir={profile}", f"--window-size={W},{H}", f"http://127.0.0.1:{port}/"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ok = done.wait(seconds + 60)
chrome.terminate()
try:
    chrome.wait(10)
except subprocess.TimeoutExpired:
    chrome.kill()
server.shutdown()
shutil.rmtree(profile, ignore_errors=True)
if not ok:
    sys.exit("no result from Chrome")


def med(v):
    v = sorted(v)
    return v[len(v) // 2] if v else float("nan")


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))] if v else float("nan")


s = result["samples"]
d1 = [x[1] for x in s]; d2 = [x[2] for x in s]; d = [x[3] for x in s]
slow = sum(1 for x in d if x > 6)
print(f"{os.path.basename(path)}: {len(markup)} chars, {W}x{H}, {seconds:.0f} s, {len(s)} samples")
print(f"  draw ms (64x40): first {med(d1):.2f} median / {pct(d1, .9):.2f} p90, second {med(d2):.2f} median")
print(f"  score per sample: median {med(d):.2f} ms, p90 {pct(d, .9):.2f} ms; slow (>6 ms): {slow}/{len(s)} = {100 * slow / max(1, len(s)):.0f}%")
print(f"  3-second windows: {[w[1] for w in result['windows']]}")
print(f"  full-size copy ms: median {med(result['sheets']):.1f}, p90 {pct(result['sheets'], .9):.1f}")
print("  VERDICT: " + (f"HELD STILL after {result['heldAt'] / 1000:.1f} s" if result["heldAt"] is not None else "keeps playing"))
