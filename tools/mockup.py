#!/usr/bin/env python3
"""Render a demo's homepage on a phone and save it as a PNG mockup for emails.

Usage:  python3 tools/mockup.py <slug> [out.png]
Run from the repo root. Renders the local file <slug>/index.html (not the live URL),
so it works offline. Requires playwright + google-chrome, and Pillow.
Output defaults to /tmp/mockups/<slug>.png (kept out of the repo).
"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFilter

slug = sys.argv[1]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/mockups") / f"{slug}.png"
out.parent.mkdir(parents=True, exist_ok=True)
page_file = Path(slug, "index.html").resolve()
if not page_file.exists():
    sys.exit(f"missing {page_file}")

W, H, SCALE = 390, 780, 2          # phone viewport (CSS px) and device pixel ratio
shot = Path("/tmp/mockups") / f"{slug}-raw.png"
chrome = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
    pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
    pg.goto(page_file.as_uri())
    pg.wait_for_timeout(1500)
    # hide the "preview" banner and the sticky call bar so the shot looks like the real site
    pg.add_style_tag(content=".preview{display:none!important}.top{padding-top:38px}")
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(shot))
    b.close()

screen = Image.open(shot).convert("RGB")
sw, sh = screen.size
bezel, radius = 26, 110
pw, ph = sw + bezel * 2, sh + bezel * 2
pad = 70
canvas = Image.new("RGB", (pw + pad * 2, ph + pad * 2), (236, 240, 243))

# soft shadow
shadow = Image.new("L", canvas.size, 0)
ImageDraw.Draw(shadow).rounded_rectangle([pad + 10, pad + 24, pad + pw + 10, pad + ph + 24], radius, fill=110)
shadow = shadow.filter(ImageFilter.GaussianBlur(28))
canvas.paste((150, 160, 170), mask=shadow)

# phone body
d = ImageDraw.Draw(canvas)
d.rounded_rectangle([pad, pad, pad + pw, pad + ph], radius, fill=(22, 24, 28))

# screen with rounded corners
mask = Image.new("L", (sw, sh), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw, sh], radius - bezel, fill=255)
canvas.paste(screen, (pad + bezel, pad + bezel), mask)

# notch pill
nx = pad + pw // 2
d.rounded_rectangle([nx - 120, pad + bezel + 18, nx + 120, pad + bezel + 70], 26, fill=(22, 24, 28))

canvas = canvas.resize((canvas.width // 2, canvas.height // 2), Image.LANCZOS)
canvas.save(out, optimize=True)
print(out)
