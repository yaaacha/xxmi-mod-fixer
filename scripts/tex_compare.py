#!/usr/bin/env python3
"""Visually match mod textures against dumped game textures.

Needs Pillow + numpy (install into a throw-away venv, see references/platforms.md).
BC7 / BC1 / BC3 (incl. DX10-header sRGB variants) are decoded by Pillow; other
formats fall back to the .jpg 3DMigoto writes next to the .dds.

Usage:
  python tex_compare.py --mod <mod Textures dir> --dump <FrameAnalysis dir> \
         --hashes h1 h2 ...      # dumped texture hashes to identify (from dump_draws.py)
         [--sheet out_dir]       # also write mod.png / dump.png contact sheets to eyeball

Output: for each dumped hash, the 3 most similar mod textures (Pearson correlation of
128x128 RGB thumbnails).  1.00 = identical image (mod ships an unmodified vanilla copy).
Edited textures score lower; then decide by component + slot role (see SKILL.md):
  sRGB BC7 = diffuse, linear BC7 olive/blue = normal/light map, BC1 red/green = material mask.
Solid-colour textures correlate with everything - never trust a match on those.
"""
import argparse
import io
import os
import re
import struct
import sys

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow and numpy are required: python -m venv .venv && .venv/bin/pip install pillow numpy")

N = 128
_DX10_TO_FOURCC = {71: b"DXT1", 72: b"DXT1", 74: b"DXT3", 75: b"DXT3", 77: b"DXT5", 78: b"DXT5"}


def open_any(path):
    b = open(path, "rb").read()
    if path.lower().endswith(".dds") and b[84:88] == b"DX10":
        fmt = struct.unpack("<I", b[128:132])[0]
        if fmt in _DX10_TO_FOURCC:  # Pillow lacks some sRGB DX10 variants; same bits as legacy FourCC
            b = b[:84] + _DX10_TO_FOURCC[fmt] + b[88:128] + b[148:]
    return Image.open(io.BytesIO(b))


def thumb(path):
    try:
        return np.asarray(open_any(path).convert("RGB").resize((N, N), Image.BILINEAR), dtype=np.float32)
    except Exception as e:  # noqa: BLE001
        alt = os.path.splitext(path)[0] + ".jpg"
        if path.endswith(".dds") and os.path.exists(alt):
            return thumb(alt)
        print(f"  ! cannot decode {os.path.basename(path)}: {e}", file=sys.stderr)
        return None


def corr(a, b):
    x = a.ravel() - a.mean()
    y = b.ravel() - b.mean()
    d = float(np.sqrt((x * x).sum() * (y * y).sum()))
    return float((x * y).sum() / d) if d else 0.0


def sheet(images, path):
    keys = list(images)
    cols = 6
    rows = (len(keys) + cols - 1) // cols
    im = Image.new("RGB", (cols * N, rows * (N + 14)), "white")
    dr = ImageDraw.Draw(im)
    for i, k in enumerate(keys):
        x, y = (i % cols) * N, (i // cols) * (N + 14)
        im.paste(Image.fromarray(images[k].astype(np.uint8)), (x, y))
        dr.text((x + 2, y + N), k[:20], fill="black")
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True)
    ap.add_argument("--dump", required=True)
    ap.add_argument("--hashes", nargs="+", required=True)
    ap.add_argument("--sheet")
    a = ap.parse_args()

    mod = {}
    for fn in sorted(os.listdir(a.mod)):
        if fn.lower().endswith((".dds", ".png", ".jpg")):
            m = re.search(r"t=([0-9a-f]{8})", fn)
            key = m.group(1) if m else os.path.splitext(fn)[0]
            t = thumb(os.path.join(a.mod, fn))
            if t is not None:
                mod[key] = t
    files = os.listdir(a.dump)
    dump = {}
    for h in a.hashes:
        cand = [f for f in files if f"={h}" in f and f.endswith(".dds")] or \
               [f for f in files if f"={h}" in f and f.endswith(".jpg")]
        if not cand:
            print(f"{h}: not found in dump")
            continue
        t = thumb(os.path.join(a.dump, cand[0]))
        if t is not None:
            dump[h] = t
    for h, t in dump.items():
        best = sorted(((corr(t, m), k) for k, m in mod.items()), reverse=True)[:3]
        flat = " (near-solid, unreliable)" if t.std() < 6 else ""
        print(f"{h}{flat}: " + "  ".join(f"{k}:{v:.2f}" for v, k in best))
    if a.sheet:
        os.makedirs(a.sheet, exist_ok=True)
        sheet(mod, os.path.join(a.sheet, "mod.png"))
        sheet(dump, os.path.join(a.sheet, "dump.png"))
        print("contact sheets written to", a.sheet)


if __name__ == "__main__":
    main()
