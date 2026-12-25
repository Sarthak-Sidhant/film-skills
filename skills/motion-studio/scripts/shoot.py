#!/usr/bin/env python3
"""Photograph a page that exposes window.studio (see assets/stage.html).

  shoot.py index.html --stills 6 --out out/block      evenly spaced stills + sheet.png
  shoot.py index.html --at 0,2.1,3.5 --out out/look1  stills at exact seconds + sheet.png
  shoot.py index.html --strip 4.2 --out out/hit       8 frames in a row around 4.2 s + strip png
  shoot.py index.html --probe out/probe.json --repeat 1.37 --loop    numbers for motion.py
  shoot.py index.html --time                          time 10 frames, estimate the full render
  shoot.py index.html --frames --jobs 3 --out out/frames             every frame, resumable

Modes can be combined. Exit code 0 = all good, 1 = a check failed or the page threw an error,
2 = it could not run. Needs Python 3.9+ with playwright, Chrome or Chromium, and ffmpeg.
"""
import argparse, base64, functools, hashlib, http.server, json, os, re, subprocess, sys, threading, time
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

FAILS = []


def die(msg):
    print("ERROR: " + msg, file=sys.stderr, flush=True)
    sys.exit(2)


def fail(msg):
    FAILS.append(msg)
    print("FAIL  " + msg, flush=True)


# ---------------------------------------------------------------- local server

class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm",
                           ".json": "application/json", ".glb": "model/gltf-binary", ".gltf": "model/gltf+json",
                           ".svg": "image/svg+xml", ".hdr": "application/octet-stream"})
    served = {}

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.startswith("/favicon.ico"):
            self.send_response(204)
            return self.end_headers()
        p = self.translate_path(self.path)
        if os.path.isfile(p):
            st = os.stat(p)
            Handler.served[unquote(urlsplit(self.path).path)] = [st.st_size, st.st_mtime_ns]
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            pass


def serve(root):
    h = functools.partial(Handler, directory=str(root))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return "http://127.0.0.1:%d" % s.server_port


# ---------------------------------------------------------------- browser

# Counts calls that make a frame depend on something other than t.
WATCH = """(() => {
  const w = window.__watch = { on: false, random: 0, date: 0 };
  const r = Math.random; Math.random = function () { if (w.on) w.random++; return r(); };
  const n = Date.now; Date.now = function () { if (w.on) w.date++; return n.call(Date); };
})();"""

# Draw t, then wait until the browser has really put it on screen.
SEEK = """async (t) => {
  window.__watch.on = true;
  try { await window.studio.seek(t); } finally { window.__watch.on = false; }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
}"""

# Pixel facts and comparisons, done in the browser so no image library is needed.
STATS = """async ([a, b]) => {
  const load = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode();
    const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0);
    return x.getImageData(0, 0, c.width, c.height); };
  const A = await load(a), p = A.data, n = p.length / 4;
  let sum = 0, sq = 0, white = 0, black = 0;
  for (let i = 0; i < p.length; i += 4) { const y = .2126 * p[i] + .7152 * p[i + 1] + .0722 * p[i + 2];
    sum += y; sq += y * y; if (Math.min(p[i], p[i + 1], p[i + 2]) >= 253) white++; if (y <= 2) black++; }
  const mean = sum / n, out = { mean, sd: Math.sqrt(Math.max(0, sq / n - mean * mean)), white: white / n, black: black / n };
  if (!b) return out;
  const B = await load(b), q = B.data; if (q.length !== p.length) return { size: true };
  const G = 12, tile = new Float64Array(G * G), cnt = new Float64Array(G * G); let max = 0, changed = 0;
  for (let i = 0, k = 0; i < p.length; i += 4, k++) {
    const d = Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2]));
    if (d > max) max = d; if (d > 0) changed++;
    const g = Math.floor((k % A.width) * G / A.width) + G * Math.floor(Math.floor(k / A.width) * G / A.height);
    tile[g] += d; cnt[g]++; }
  let worst = 0; for (let g = 0; g < G * G; g++) worst = Math.max(worst, tile[g] / cnt[g]);
  return { ...out, max, changed: changed / n, worst };
}"""


class Shooter:
    def __init__(self, pw, a, url):
        self.a, self.url, self.errors = a, url, []
        args = ["--force-color-profile=srgb", "--disable-lcd-text", "--font-render-hinting=none", "--hide-scrollbars",
                "--ignore-gpu-blocklist", "--enable-unsafe-webgpu", "--autoplay-policy=no-user-gesture-required"]
        if a.software:
            args += ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        elif sys.platform == "darwin":
            args += ["--use-angle=metal"]
        why = []
        for ch in ([a.channel] if a.channel else ["chrome", "chromium", None]):
            try:
                self.browser = pw.chromium.launch(headless=not a.headed, args=args, **({"channel": ch} if ch else {}))
                break
            except Exception as e:
                why.append("%s: %s" % (ch or "default", str(e).strip().splitlines()[0]))
        else:
            die("no Chrome or Chromium could be started.\n  " + "\n  ".join(why) +
                "\nInstall Google Chrome, or ask the user before running: python -m playwright install chromium")
        self.tool = self.browser.new_page()
        self.tool.set_content("<body></body>")
        self.page = None
        self.open()

    def open(self):
        if self.page:
            self.page.context.close()
        ctx = self.browser.new_context(viewport={"width": 1080, "height": 1350}, device_scale_factor=self.a.scale)
        p = self.page = ctx.new_page()
        p.add_init_script(WATCH)
        p.on("pageerror", lambda e: self.note("page error: " + str(e).splitlines()[0]))
        p.on("console", lambda m: self.note("console error: " + m.text[:300])
             if m.type == "error" and "Failed to load resource" not in m.text else None)
        p.on("response", lambda r: self.note("HTTP %d: %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.on("requestfailed", lambda r: self.note("request failed: " + r.url))
        p.goto(self.url, wait_until="load", timeout=self.a.timeout * 1000)
        try:
            p.wait_for_function("window.studio && typeof window.studio.seek === 'function'", timeout=20000)
        except Exception:
            self.report()
            die("the page never set window.studio with a seek(t) function. Start from assets/stage.html.")
        s = self.studio = p.evaluate("""() => { const s = studio; return { width: s.width, height: s.height, fps: s.fps,
            duration: s.duration, contacts: s.contacts || {}, hits: s.hits || [], heroSize: s.heroSize || null }; }""")
        for k in ("width", "height", "fps", "duration"):
            if not isinstance(s[k], (int, float)) or not s[k] > 0:
                die("studio.%s must be a number above 0, it is %r" % (k, s[k]))
        p.set_viewport_size({"width": int(s["width"]), "height": int(s["height"])})
        try:
            p.evaluate("""ms => Promise.race([Promise.resolve(studio.ready).then(() => document.fonts.ready).then(() => 1),
                new Promise((_, no) => setTimeout(() => no(new Error('studio.ready took longer than --timeout')), ms))])""",
                       self.a.timeout * 1000)
        except Exception as e:
            self.report()
            die("studio.ready failed: " + str(e).splitlines()[0])
        # hits and contacts are often filled in by the physics bake, so read them again now
        s.update(p.evaluate("() => ({ contacts: studio.contacts || {}, hits: studio.hits || [] })"))
        self.fps = self.a.fps or s["fps"]
        self.dur = s["duration"]
        self.n = max(1, int(round(self.dur * self.fps)))

    def note(self, m):
        if m not in self.errors:
            self.errors.append(m)

    def report(self):
        for m in self.errors[:12]:
            fail(m)
        self.errors = []

    def gpu(self):
        return self.page.evaluate("""() => { const g = document.createElement('canvas').getContext('webgl2');
            if (!g) return 'no WebGL2'; const e = g.getExtension('WEBGL_debug_renderer_info');
            return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; }""")

    def seek(self, t):
        try:
            self.page.evaluate(SEEK, t)
        except Exception as e:
            self.report()
            die("seek(%.4f) failed: %s" % (t, str(e).splitlines()[0]))

    def shot(self, t, path=None):
        self.seek(t)
        png = self.page.screenshot(type="png", animations="allow", caret="hide", timeout=120000)
        if path:
            write(path, png)
        return png

    def stats(self, a, b=None):
        e = lambda x: base64.b64encode(x).decode() if x else None
        return self.tool.evaluate(STATS, [e(a), e(b)])

    def sheet(self, items, path, cols=None):
        """items: [(label, png)]. Fits the pictures into one image about 1900 px wide."""
        n, w, h = len(items), self.studio["width"], self.studio["height"]
        cols = cols or (min(n, 4) if n > 6 else min(n, 3) if h <= w * 1.5 else min(n, 6))
        cw = min(1900 // cols, int(w * self.a.scale))
        cells = "".join('<div><img src="data:image/png;base64,%s"><p>%s</p></div>' %
                        (base64.b64encode(p).decode(), l) for l, p in items)
        pg = self.browser.new_page(viewport={"width": cw * cols + 8 * (cols + 1), "height": 600})
        pg.set_content("<style>body{margin:0;background:#777;font:600 17px system-ui;color:#fff}main{display:grid;gap:8px;"
                       "padding:8px;grid-template-columns:repeat(%d,%dpx)}img{width:100%%;display:block}p{margin:4px 0}"
                       "</style><main>%s</main>" % (cols, cw, cells))
        pg.evaluate("Promise.all([...document.images].map(i => i.decode()))")
        write(path, pg.screenshot(full_page=True))
        pg.close()
        print("sheet  %s" % path, flush=True)


def write(path, data):
    """Write to a side file first, so a stopped render never leaves half a picture."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part%d" % os.getpid())
    tmp.write_bytes(data)
    os.replace(tmp, path)


def ssim(a, b):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(a), "-i", str(b), "-lavfi",
                        "[0]format=gbrp[x];[1]format=gbrp[y];[x][y]ssim", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"All:([\d.]+)", r.stderr)
    if not m:
        die("ffmpeg could not compare the pictures: " + r.stderr.strip()[-300:])
    return float(m.group(1))


# ---------------------------------------------------------------- modes

def stills(s, out, times):
    items, last, slow = [], None, []
    for t in times:
        f = min(max(int(round(t * s.fps)), 0), s.n - 1)     # always a frame that is really in the film
        t = f / s.fps
        a = time.time()
        png = s.shot(t)
        slow.append(time.time() - a)
        name = "t_%06.2f.png" % t
        if any(name == i[2] for i in items):
            name = "t_%08.4f.png" % t
        write(out / name, png)
        st = s.stats(png)
        print("still  %-14s %.2f s   brightness %3.0f/255  contrast %3.0f  pure white %4.1f%%  pure black %4.1f%%" %
              (name, slow[-1], st["mean"], st["sd"], st["white"] * 100, st["black"] * 100), flush=True)
        if st["sd"] < 2:
            (fail if f == 0 else lambda m: print("LOOK  " + m))("%s is one flat colour: nothing is visible" % name)
        if last == png:
            print("LOOK  %s is identical to the still before it: nothing moved" % name)
        last = png
        items.append(("%.2f s" % t, png, name))
    s.sheet([(l, p) for l, p, _ in items], out / "sheet.png")
    per = sorted(slow)[len(slow) // 2]      # the first still also compiles shaders, so not the average
    print("speed  %.2f s per still, all %d frames about %s one at a time" % (per, s.n, clock(per * s.n)))


def strip(s, out, mid, count):
    f0 = min(max(int(round(mid * s.fps)) - count // 2, 0), max(0, s.n - count))
    items = [("f%d  %.3f s" % (f, f / s.fps), s.shot(f / s.fps)) for f in range(f0, min(f0 + count, s.n))]
    s.sheet(items, out / ("strip_%06.2f.png" % mid), cols=min(4, len(items)))


def clock(sec):
    return "%d s" % round(sec) if sec < 90 else "%.1f min" % (sec / 60) if sec < 5400 else "%.1f h" % (sec / 3600)


def timing(s, jobs):
    s.shot(0)       # the first picture also compiles shaders, so it does not count
    a = time.time()
    for i in range(10):
        s.shot(int(i * (s.n - 1) / 9) / s.fps)
    per = (time.time() - a) / 10
    print("time   %.3f s per frame at scale %g. %d frames: about %s with one job" % (per, s.a.scale, s.n, clock(per * s.n)))
    print("       --jobs helps when the scene waits on the CPU. Time a short --frames run before you promise a number.")


def repeat(s, out, t):
    first = s.shot(t, out / "repeat_a.png")
    s.seek(0)
    s.seek(min(s.dur, t + s.dur * .37) if t < s.dur / 2 else t * .4)
    again = s.shot(t, out / "repeat_b.png")
    s.open()
    fresh = s.shot(t, out / "repeat_c.png")
    for label, png in (("after jumping around", again), ("after a page reload", fresh)):
        if png == first:
            print("PASS  t=%g %s: identical image" % (t, label))
            continue
        d = s.stats(first, png)
        if d.get("max") == 0:
            print("PASS  t=%g %s: identical pixels" % (t, label))
        else:
            fail("t=%g %s: %.2f%% of pixels differ, by up to %d/255. Something depends on more than t. "
                 "Compare %s/repeat_*.png" % (t, label, d["changed"] * 100, d["max"], out))


def loop(s, out):
    a = s.shot(0, out / "loop_first.png")
    b = s.shot(s.dur, out / "loop_end.png")
    n = s.shot(1 / s.fps, out / "loop_second.png")
    v, d = ssim(out / "loop_first.png", out / "loop_end.png"), s.stats(a, b)
    step = s.stats(a, n)
    (print if v >= .999 else fail)("%sloop seam: SSIM %.5f between seek(0) and seek(%g), needs 0.999" %
                                   ("PASS  " if v >= .999 else "", v, s.dur))
    if v >= .999 and d["worst"] > max(2, step["worst"] * .5):
        print("LOOK  one small area still jumps at the seam (%.1f/255 there, a normal frame step is %.1f). "
              "SSIM misses small objects." % (d["worst"], step["worst"]))


def probe(s, path, is_loop):
    if not s.page.evaluate("typeof studio.probe === 'function'"):
        die("--probe needs studio.probe(t) in the page, returning { name: [x, y, z] }")
    data = s.page.evaluate("""async ([n, fps, dur]) => { const pts = {}; const T = [];
        for (let i = 0; i <= n; i++) { const t = i === n ? dur : i / fps; T.push(t); await studio.seek(t);
          const p = await studio.probe(t);
          for (const k in p) (pts[k] = pts[k] || []).push(Array.from(p[k], Number)); }
        return { times: T, points: pts }; }""", [s.n, s.fps, s.dur])
    for k, v in data["points"].items():
        if len(v) != s.n + 1:
            die("probe point '%s' is missing in some frames. Return every point every time." % k)
    st = s.studio
    data.update(fps=s.fps, duration=s.dur, frames=s.n, loop=is_loop, contacts=st["contacts"], hits=st["hits"],
                heroSize=st["heroSize"])
    write(path, json.dumps(data).encode())
    print("probe  %s: %d points, %d frames. Next: motion.py %s" % (path, len(data["points"]), s.n, path))


def frames(s, out, a):
    k, of = (int(x) for x in a.slice.split("/")) if a.slice else (0, 1)
    lo = int(round((a.start or 0) * s.fps))
    hi = min(s.n, int(round((a.end if a.end is not None else s.dur) * s.fps)))
    want = [f for f in range(lo, hi) if f % of == k]
    sig = {"scale": a.scale, "fps": s.fps, "duration": s.dur, "width": s.studio["width"], "height": s.studio["height"],
           "source": hashlib.sha256(json.dumps(sorted(Handler.served.items())).encode()).hexdigest()[:16]}
    mark = out / "render.json"
    have = any(out.glob("f_*.png")) if out.exists() else False
    if have and not a.slice:
        old = json.loads(mark.read_text()) if mark.exists() else None
        if old != sig and not a.keep:
            die("%s holds frames from another version of the scene or other settings. Use a new --out folder, delete "
                "that one, or pass --keep to redraw only what is missing." % out)
    if not a.slice:
        write(mark, json.dumps(sig, indent=1).encode())
    todo = [f for f in want if not (out / ("f_%05d.png" % f)).exists()]
    if not a.slice:
        print("frames %d to draw, %d already there, %d job%s" % (len(todo), len(want) - len(todo), a.jobs, "s"[:a.jobs > 1]),
              flush=True)
    if a.jobs > 1 and not a.slice and len(todo) > a.jobs:
        return True, want
    t0 = shown = time.time()
    for i, f in enumerate(todo):
        s.shot(f / s.fps, out / ("f_%05d.png" % f))
        if time.time() - shown > 10 and k == 0:
            shown = time.time()
            print("       %d/%d, about %s left" % (i + 1, len(todo), clock((shown - t0) / (i + 1) * (len(todo) - i - 1))), flush=True)
    return False, want


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("page")
    p.add_argument("--out", type=Path, default=Path("out/shoot"), help="folder for pictures (default out/shoot)")
    p.add_argument("--stills", type=int, metavar="N", help="N evenly spaced stills, first and last frame included")
    p.add_argument("--at", metavar="S,S", help="stills at these seconds")
    p.add_argument("--strip", type=float, action="append", metavar="S", help="frames in a row around this second (repeatable)")
    p.add_argument("--strip-count", type=int, default=8)
    p.add_argument("--probe", type=Path, metavar="FILE", help="write studio.probe for every frame")
    p.add_argument("--repeat", type=float, metavar="S", help="draw this second three ways, images must be identical")
    p.add_argument("--loop", action="store_true", help="compare seek(0) with seek(duration)")
    p.add_argument("--time", action="store_true", help="time 10 frames and estimate the full render")
    p.add_argument("--frames", action="store_true", help="draw every frame as f_00000.png, skipping finished ones")
    p.add_argument("--from", dest="start", type=float, metavar="S", help="with --frames: start second")
    p.add_argument("--to", dest="end", type=float, metavar="S", help="with --frames: end second")
    p.add_argument("--jobs", type=int, default=1, help="with --frames: browsers side by side (2 to 4)")
    p.add_argument("--keep", action="store_true", help="with --frames: keep old frames even if the scene changed")
    p.add_argument("--scale", type=float, default=1, help="0.5 for drafts, 2 for a double size master")
    p.add_argument("--fps", type=float, help="override studio.fps, for example 30 for a draft")
    p.add_argument("--root", type=Path, help="folder to serve, if the page loads files above its own folder")
    p.add_argument("--software", action="store_true", help="draw on the CPU")
    p.add_argument("--channel", help="browser to use: chrome, chromium, msedge")
    p.add_argument("--headed", action="store_true", help="show the browser window")
    p.add_argument("--timeout", type=int, default=300, help="seconds allowed for loading and baking (default 300)")
    p.add_argument("--slice", help=argparse.SUPPRESS)
    a = p.parse_args()
    if not (a.stills or a.at or a.strip or a.probe or a.repeat is not None or a.loop or a.time or a.frames):
        a.stills = 6
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        die("this Python (%s) has no playwright. Look for another Python that has it, or ask the user before running:\n"
            "  %s -m pip install playwright" % (sys.executable, sys.executable))
    page = a.page.split("?")
    file = Path(page[0]).resolve()
    if not file.is_file():
        die("no such page: %s" % file)
    root = (a.root or file.parent).resolve()
    if root not in file.parents:
        die("--root %s does not contain the page" % root)
    url = serve(root) + "/" + quote(file.relative_to(root).as_posix()) + "?" + "&".join(page[1:] + ["shoot=1"])

    with sync_playwright() as pw:
        s = Shooter(pw, a, url)
        st = s.studio
        if not a.slice:
            print("page   %gx%g, %g fps, %g s, %d frames, scale %g, GPU: %s" %
                  (st["width"], st["height"], s.fps, s.dur, s.n, a.scale, s.gpu()), flush=True)
        if a.stills:
            stills(s, a.out, [i * (s.n - 1) / max(1, a.stills - 1) / s.fps for i in range(a.stills)])
        if a.at:
            stills(s, a.out, [float(x) for x in a.at.split(",")])
        for m in a.strip or []:
            strip(s, a.out, m, a.strip_count)
        if a.time:
            timing(s, a.jobs)
        if a.probe:
            probe(s, a.probe, a.loop)
        side = a.probe.parent if a.probe else a.out
        if a.repeat is not None:
            repeat(s, side, a.repeat)
        if a.loop:
            loop(s, side)
        fan, want = frames(s, a.out, a) if a.frames else (False, [])
        w = s.page.evaluate("window.__watch")
        for name, call in (("random", "Math.random"), ("date", "Date.now")):
            if w[name]:
                print("LOOK  seek() called %s %d times. Frames that use it cannot be repeated." % (call, w[name]))
        s.report()
        s.browser.close()

    if fan:
        t0 = time.time()
        me = [sys.executable, os.path.abspath(__file__)] + sys.argv[1:]
        kids = [subprocess.Popen(me + ["--slice", "%d/%d" % (k, a.jobs)]) for k in range(a.jobs)]
        try:
            codes = [k.wait() for k in kids]
        except KeyboardInterrupt:
            for k in kids:
                k.terminate()
            die("stopped. Run the same command again to continue.")
        if any(codes):
            fail("a render job stopped early. Run the same command again to continue.")
        else:
            print("       done in %s" % clock(time.time() - t0))
    if a.frames and not a.slice:
        gone = [f for f in want if not (a.out / ("f_%05d.png" % f)).exists()]
        if gone:
            fail("%d frames are missing, the first is %d" % (len(gone), gone[0]))
        else:
            print("PASS  all %d frames are in %s" % (len(want), a.out))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
