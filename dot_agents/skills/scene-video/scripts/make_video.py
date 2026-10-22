#!/usr/bin/env python3
"""Render a comparison video of animated single-file HTML scenes: one headless-Chromium pane per lane,
captured on a shared frame schedule so panes stay in sync, composed with ffmpeg (row, or 2x2 grid at four
lanes) and stamped with each lane's label.

Usage:
  uv run --with playwright python make_video.py OUT.mp4 -l tf1=a.html -l default=b.html \
      [--seconds 8] [--fps 30] [--pane 960x600] [--grid] [--settle 1.0] [--crf 20] [--quality 85]

Requires: chromium + ffmpeg on PATH, playwright's Chromium build (~/.cache/ms-playwright), any bold sans
font for labels. A scene that imports a CDN (three.js) needs network access at capture time."""
import argparse, glob, json, os, subprocess, sys, tempfile, time

FONT_CANDIDATES = ["/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
                   "/usr/share/fonts/T/DejaVu/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/noto/NotoSans-Bold.ttf"]
ACCENTS = ["#ff7a1a", "#3b82f6", "#22c55e", "#a855f7"]  # per-lane card accent, in lane order


def find_font():
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    for pat in ("/usr/share/fonts/**/*Sans-Bold.ttf", "/usr/share/fonts/**/*Bold.ttf"):
        hits = sorted(glob.glob(pat, recursive=True))
        if hits:
            return hits[0]
    return None


def capture(lanes, w, h, seconds, fps, settle, quality, tmp, scroll=True, stats=None, sub=None, headed=False):
    """Capture every pane concurrently via CDP screencast (frames arrive as the page renders them, so the
    clip runs at true speed no matter how slow per-frame grab is) and write one concat file per pane."""
    import base64, threading
    from playwright.sync_api import sync_playwright
    got = {i: [] for i in range(len(lanes))}   # index -> [(t, path)]

    def shoot(i, label, path):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            try:
                page.goto(f"file://{os.path.abspath(path)}", wait_until="load", timeout=60000)
            except Exception:
                page.goto(f"file://{os.path.abspath(path)}", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(int(settle * 1000))
            if scroll:
                page.evaluate(
                    "() => { const el = document.querySelector('canvas, svg'); "
                    "if (el) el.scrollIntoView({ block: 'center' }); }")
                page.wait_for_timeout(300)
            if stats or sub:
                accent = ACCENTS[i % len(ACCENTS)]
                page.evaluate(
                    """(data) => {
                        let el = document.getElementById('__scenevideo_stats');
                        if (!el) {
                            el = document.createElement('div');
                            el.id = '__scenevideo_stats';
                            el.style.cssText = 'position:fixed;left:16px;top:16px;z-index:2147483647;' +
                                'background:linear-gradient(135deg,rgba(12,12,18,.86),rgba(12,12,18,.62));' +
                                'border-radius:12px;padding:12px 22px 13px 15px;border-left:5px solid ' + data.accent +
                                ';box-shadow:0 2px 18px rgba(0,0,0,.38);font-family:system-ui,-apple-system,sans-serif;' +
                                'pointer-events:none;white-space:pre';
                            el.innerHTML = '<div style="font-size:31px;font-weight:800;letter-spacing:-.015em;' +
                                'color:#fff">' + data.name + '</div>' +
                                (data.sub ? '<div style="font-size:16px;color:#c6c6d2;margin-top:6px;' +
                                    'letter-spacing:.012em">' + data.sub + '</div>' : '') +
                                (data.stat ? '<div style="font-size:16px;color:#c6c6d2;margin-top:3px;' +
                                    'letter-spacing:.012em;font-variant-numeric:tabular-nums">' + data.stat + '</div>' : '');
                            document.body.appendChild(el);
                        }
                    }""", {"name": label, "sub": (sub or {}).get(label, ""),
                           "stat": (stats or {}).get(label, ""), "accent": accent})
            client = page.context.new_cdp_session(page)
            frames = []
            done = threading.Event()

            def on_frame(param):
                if done.is_set():
                    return
                t = time.perf_counter()
                name = f"{tmp}/{i}-{len(frames):05d}.jpg"
                open(name, "wb").write(base64.b64decode(param["data"]))
                frames.append((t, name))
                client.send("Page.screencastFrameAck", {"sessionId": param["sessionId"]})

            client.on("Page.screencastFrame", on_frame)
            client.send("Page.startScreencast", {"format": "jpeg", "quality": quality,
                                                 "maxWidth": w * 2, "maxHeight": h * 2,
                                                 "everyNthFrame": 1})
            start = time.perf_counter()   # each pane's window is its own; panes only need equal duration
            deadline = start + seconds
            while time.perf_counter() < deadline:
                page.wait_for_timeout(50)  # sync API dispatches CDP events only inside playwright calls
            done.set()
            try:
                client.send("Page.stopScreencast")
            except Exception:
                pass
            got[i] = [(t, n) for t, n in frames if start <= t <= start + seconds]
            print(f"  {label}: {len(got[i])} frames over {seconds:.0f}s "
                  f"({len(got[i]) / seconds:.1f} fps)", file=sys.stderr)
            browser.close()

    threads = [threading.Thread(target=shoot, args=(i, label, path))
               for i, (label, path) in enumerate(lanes)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    concat = []
    for i in range(len(lanes)):
        frames = got[i]
        if not frames:
            sys.exit(f"lane {lanes[i][0]} produced no frames")
        f = open(f"{tmp}/pane{i}.concat", "w")
        for k, (t, name) in enumerate(frames):
            dur = (frames[k + 1][0] - t) if k + 1 < len(frames) else max(0.04, seconds - (t - frames[0][0]))
            f.write(f"file '{name}'\nduration {dur:.4f}\n")
        f.write(f"file '{frames[-1][1]}'\n")
        f.close()
        concat.append(f"{tmp}/pane{i}.concat")
    return concat


def ff(args):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *args], check=True)


def compose(lanes, tmp, out, w, h, fps, font, crf, grid, preset, title=None, meta=None):
    panes = []
    for i, (label, _) in enumerate(lanes):
        pane = f"{tmp}/pane{i}.mp4"
        panes.append(pane)
        vf = f"scale={w}:{h}:flags=lanczos,setsar=1"
        if font:
            esc = label.replace("\\", "\\\\").replace(":", r"\:").replace("'", r"\'")
            fs = max(28, h // 16)
            vf += (f",drawtext=fontfile={font}:text='{esc}':x=20:y=20:fontsize={fs}:"
                   f"fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=14")
        if i < len(panes) - 1 or len(lanes) == 1:
            pass  # the last pane needs no separator; middle/right ones get a black edge via stack order
        vf += ",pad=iw+4:ih:0:0:black" if i < len(lanes) - 1 else ""
        ff(["-f", "concat", "-safe", "0", "-i", f"{tmp}/pane{i}.concat",
            "-vf", f"fps={fps},{vf}",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", pane])
    n = len(panes)
    if n == 1:
        chain = "[0:v]null[stacked]"
    elif n == 4 or (grid and n > 2):
        layout = "0_0|w0_0|0_h0|w0_h0" if n == 4 else "0_0|w0_0|0_h0"
        chain = "".join(f"[{k}:v]" for k in range(n)) + f"xstack=inputs={n}:layout={layout}[stacked]"
    else:
        chain = "".join(f"[{k}:v]" for k in range(n)) + f"hstack=inputs={n}[stacked]"
    last = "[stacked]"
    if (title or meta) and font:
        band = max(56, h // 10)
        parts = []
        if title:
            esc = title.replace("\\", "\\\\").replace(":", r"\:").replace("'", r"\'")
            fs = max(30, h // 16)
            parts.append("drawtext=fontfile=%s:text='%s':x=24:y=%d:fontsize=%d:fontcolor=white"
                         % (font, esc, (band - fs) // 2, fs))
        if meta:
            esc = meta.replace("\\", "\\\\").replace(":", r"\:").replace("'", r"\'")
            fs = max(18, h // 34)
            parts.append("drawtext=fontfile=%s:text='%s':x=w-text_w-24:y=%d:fontsize=%d:fontcolor=0x9a9aa4"
                         % (font, esc, (band - fs) // 2, fs))
        chain += (";[stacked]pad=iw:ih+%d:0:%d:color=0x0e0e12," % (band, band)
                  + ",".join(parts) + "[vout]")
        last = "[vout]"
    inputs = []
    for p in panes:
        inputs += ["-i", p]
    ff(inputs + ["-filter_complex", chain, "-map", last, "-c:v", "libx264", "-preset", preset,
                 "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("out")
    ap.add_argument("-l", "--lane", action="append", default=[], metavar="LABEL=FILE")
    ap.add_argument("--seconds", type=float, default=8.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--pane", default="1280x720")
    ap.add_argument("--grid", action="store_true", help="2x2 grid instead of a row")
    ap.add_argument("--settle", type=float, default=1.0, help="seconds before capture starts")
    ap.add_argument("--no-scroll", action="store_true", help="keep the page at the top; default scrolls the "
                  "first canvas/svg into view")
    ap.add_argument("--headed", action="store_true", help="render in a visible browser (real GPU — needed "
                  "for heavy WebGL, e.g. three.js transmission materials, which SwiftShader does <1 fps)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="medium", help="x264 preset (veryfast is 3-4x faster, softer)")
    ap.add_argument("--quality", type=int, default=90, help="JPEG quality of captured frames")
    ap.add_argument("--stat", action="append", default=[], metavar="LABEL=TEXT",
                    help="stats line burned into that lane's pane, bottom-left")
    ap.add_argument("--sub", action="append", default=[], metavar="LABEL=TEXT",
                    help="recipe line under the lane name, e.g. '1 DGX Spark · NVFP4 · vLLM · native MTP3'")
    ap.add_argument("--from-scenes", action="append", default=[], metavar="RESULTS_DIR",
                    help="lane = a scenebench results dir: takes scenes/<scene>-r<RUN>.html and its stats "
                    "from scenes.json (needs --scene, --run)")
    ap.add_argument("--scene")
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--title", help="banner text, left: the test name")
    ap.add_argument("--meta", help="banner text, right: protocol notes, e.g. 'Same prompt · thinking on'")
    a = ap.parse_args()
    lanes, stats = [], {}
    for spec in a.lane:
        label, _, f = spec.partition("=")
        if not _:
            label, f = os.path.basename(os.path.dirname(os.path.abspath(spec))), spec
        if not os.path.exists(f):
            sys.exit(f"no such file: {f}")
        lanes.append((label, f))
    for d in a.from_scenes:
        if not a.scene:
            sys.exit("--from-scenes needs --scene")
        sj = os.path.join(d, "scenes.json")
        s = json.load(open(sj))["summary"][a.scene]
        r = s["runs"][a.run - 1]
        f = os.path.join(d, "scenes", f"{a.scene}-r{a.run}.html")
        if not os.path.exists(f):
            sys.exit(f"no such file: {f}")
        label = os.path.basename(os.path.abspath(d)).removesuffix("-scenes")
        lanes.append((label, f))
        stats[label] = (f"{r['whole']} tok/s · peak {r['peak_10s']} · think {r.get('think_rate') or '—'} · "
                        f"answer {r.get('answer_rate') or '—'} · {r['answer_tokens']}+{r['reasoning_tokens']} tok · "
                        f"{r['seconds']}s")
    for spec in a.stat:
        label, _, text = spec.partition("=")
        stats[label] = text
    subs = {}
    for spec in a.sub:
        label, _, text = spec.partition("=")
        subs[label] = text
    if not 1 <= len(lanes) <= 4:
        sys.exit("give 1-4 lanes with -l LABEL=FILE or --from-scenes")
    w, _, h = a.pane.partition("x")
    w, h = int(w), int(h or 600)
    font = find_font()
    with tempfile.TemporaryDirectory(prefix="scenevideo-") as tmp:
        capture(lanes, w, h, a.seconds, a.fps, a.settle, a.quality, tmp,
                scroll=not a.no_scroll, stats=stats, sub=subs, headed=a.headed)
        compose(lanes, tmp, a.out, w, h, a.fps, font, a.crf, a.grid, a.preset, title=a.title, meta=a.meta)
    print(a.out)


if __name__ == "__main__":
    main()
