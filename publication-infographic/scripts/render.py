"""Render generated HTML to cropped WebP with Chrome headless.

Usage:
    python render.py <dir_or_html...> [--width 1600] [--scale 3] [--quality 92] [--pad 0]

Reads optional <dir>/_heights.json to size the viewport; crops the bottom
whitespace by scanning for the last non-white row. The page already carries
its own bottom padding inside .sheet, so --pad defaults to 0.
"""
import sys, os, json, glob, subprocess, time, tempfile
from PIL import Image, ImageChops

CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_chrome():
    for c in CANDIDATES:
        if os.path.exists(c):
            return c
    for c in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        from shutil import which
        p = which(c)
        if p:
            return p
    raise SystemExit("Chrome not found; pass --chrome <path>")


def arg(name, default):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def render(html_path, chrome, width, scale, quality, pad, height):
    d = os.path.dirname(html_path)
    fig = os.path.splitext(os.path.basename(html_path))[0]
    png = os.path.join(d, fig + ".png")
    url = "file:///" + html_path.replace("\\", "/")
    for _ in range(3):
        ud = tempfile.mkdtemp(prefix="chr_")
        subprocess.run([chrome, "--headless=new", "--hide-scrollbars", "--disable-gpu",
                        "--no-first-run", "--no-default-browser-check",
                        f"--user-data-dir={ud}", f"--force-device-scale-factor={scale}",
                        f"--window-size={width},{height}", f"--screenshot={png}", url],
                       capture_output=True)
        time.sleep(0.6)
        if os.path.exists(png) and os.path.getsize(png) > 20000:
            break
    else:
        raise RuntimeError("render failed: " + fig)
    im = Image.open(png).convert("RGB")
    diff = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255)))
    bbox = diff.getbbox()
    bottom = min(im.size[1], (bbox[3] if bbox else im.size[1]) + pad * scale)
    im = im.crop((0, 0, im.size[0], bottom))
    im.save(png)
    webp = os.path.join(d, fig + ".webp")
    im.save(webp, "WEBP", quality=int(quality), method=6)
    return im.size, os.path.getsize(webp) // 1024


if __name__ == "__main__":
    width, scale = int(arg("--width", 1600)), int(arg("--scale", 3))
    quality, pad = arg("--quality", 92), int(arg("--pad", 0))
    chrome = arg("--chrome", find_chrome())
    targets = [a for a in sys.argv[1:] if a.endswith(".html") or os.path.isdir(a)]
    if not targets:
        raise SystemExit("pass a directory or html files")
    files = []
    for t in targets:
        files += sorted(glob.glob(os.path.join(t, "*.html"))) if os.path.isdir(t) else [t]
    d = os.path.dirname(files[0]) if files else "."
    hp = os.path.join(d, "_heights.json")
    heights = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    for f in files:
        fig = os.path.splitext(os.path.basename(f))[0]
        h = max(800, min(int(heights.get(fig, 2200) * 1.05), 3600))
        size, kb = render(f, chrome, width, scale, quality, pad, h)
        print(f"{fig:10s} {size[0]}x{size[1]}  {kb}KB")
