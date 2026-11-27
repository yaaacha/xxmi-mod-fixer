#!/usr/bin/env python3
"""Identify what each `drawindexed` part of a WWMI mod actually is.

Subcommands (stdlib only):
  list   <mod_dir>                 parts from mod.ini (`; Draw Component X` + drawindexed) with
                                   triangle/vertex counts, position bounding box and UV range
  render <mod_dir> out.png [--parts 4.001 7.006 ...] [--view front|side]
                                   coloured point-cloud PNG + legend -> look at it to tell
                                   crop top / bra / shoes / chains apart
  locate <ref_mod_dir> <target_mod_dir> --range COUNT@START
                                   a merged draw in the target (e.g. a menu/UI model that
                                   draws everything at once) is split back into the reference
                                   mod's parts by matching triangle positions; prints the
                                   new drawindexed sub-ranges so toggles can be added there.

Assumes the WWMI-Tools buffer layout: Meshes/Index.buf R32_UINT, Meshes/Position.buf
R32G32B32_FLOAT (stride 12), Meshes/TexCoord.buf first UV as R16G16_FLOAT; override with
--pos-stride / --tc-stride if the mod's [Resource...Buffer] sections say otherwise.
Units are game units (WuWa: cm, Z up, -Y = back).
"""
import argparse
import array
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import IniText  # noqa: E402

COLORS = [(40, 120, 255), (230, 30, 30), (30, 170, 60), (120, 70, 20), (250, 200, 0), (200, 0, 200),
          (0, 200, 200), (255, 140, 0), (90, 90, 90), (150, 100, 255), (255, 90, 160), (0, 120, 120)]


def load(mod_dir, pos_stride=12, tc_stride=16):
    ib = array.array("I")
    ib.frombytes(open(os.path.join(mod_dir, "Meshes", "Index.buf"), "rb").read())
    raw = open(os.path.join(mod_dir, "Meshes", "Position.buf"), "rb").read()
    n = len(raw) // pos_stride
    pos = [struct.unpack_from("<3f", raw, i * pos_stride) for i in range(n)]
    tcp = os.path.join(mod_dir, "Meshes", "TexCoord.buf")
    tc = open(tcp, "rb").read() if os.path.exists(tcp) else None
    return ib, pos, tc, tc_stride


def parts_from_ini(mod_dir):
    ini = next((os.path.join(mod_dir, f) for f in os.listdir(mod_dir)
                if f.lower().endswith(".ini") and not f.upper().startswith("DISABLED")), None)
    if not ini:
        sys.exit("no ini in " + mod_dir)
    t = IniText.load(ini).text
    parts, label = [], None
    for line in t.splitlines():
        m = re.match(r"\s*;\s*Draw\s+(?:Component\s+)?(\S+)", line, re.I)
        if m:
            label = m.group(1)
        m = re.match(r"\s*drawindexed\s*=\s*(\d+)\s*,\s*(\d+)", line, re.I)
        if m:
            parts.append((label or f"@{m.group(2)}", int(m.group(1)), int(m.group(2))))
            label = None
    return parts


def cmd_list(a):
    ib, pos, tc, tcs = load(a.mod, a.pos_stride, a.tc_stride)
    for name, c, s in parts_from_ini(a.mod):
        vs = set(ib[s:s + c])
        if not vs:
            continue
        P = [pos[v] for v in vs if v < len(pos)]
        rng = lambda k: f"{min(p[k] for p in P):7.1f}..{max(p[k] for p in P):7.1f}"
        uv = ""
        if tc:
            us = [struct.unpack_from("<2e", tc, v * tcs) for v in vs]
            uv = f" u={min(x for x, _ in us):.2f}..{max(x for x, _ in us):.2f} v={min(y for _, y in us):.2f}..{max(y for _, y in us):.2f}"
        print(f"{name:10} tris={c // 3:7} verts={len(vs):7} x={rng(0)} y={rng(1)} z={rng(2)}{uv}")


def png(path, w, h, px):
    raw = b"".join(b"\x00" + bytes(px[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))


def cmd_render(a):
    ib, pos, _, _ = load(a.mod, a.pos_stride)
    parts = [p for p in parts_from_ini(a.mod) if not a.parts or p[0] in a.parts]
    allv = {v for _, c, s in parts for v in ib[s:s + c]}
    P = [pos[v] for v in allv]
    ax = 0 if a.view == "front" else 1
    lo_x, hi_x = min(p[ax] for p in P), max(p[ax] for p in P)
    lo_z, hi_z = min(p[2] for p in P), max(p[2] for p in P)
    H = 800
    sc = (H - 10) / max(hi_z - lo_z, 1e-6)
    W = int((hi_x - lo_x) * sc) + 230
    px = bytearray(b"\xff" * W * H * 3)
    for i, (name, c, s) in enumerate(parts):
        col = bytes(COLORS[i % len(COLORS)])
        for v in set(ib[s:s + c]):
            x = int(5 + (pos[v][ax] - lo_x) * sc)
            y = int(H - 5 - (pos[v][2] - lo_z) * sc)
            if 0 <= x < W and 0 <= y < H:
                px[(y * W + x) * 3:(y * W + x) * 3 + 3] = col
        # legend swatch
        for yy in range(10 + i * 18, 22 + i * 18):
            for xx in range(W - 220, W - 205):
                if yy < H:
                    px[(yy * W + xx) * 3:(yy * W + xx) * 3 + 3] = col
        print(f"{COLORS[i % len(COLORS)]} = {name}")
    png(a.out, W, H, px)
    print("written", a.out, "(legend swatches top-right are in the order printed above)")


def tri_keys(ib, pos, start, count, nd=2):
    r = lambda v: tuple(round(c, nd) for c in pos[v])
    return [tuple(r(ib[i]) for i in (j, j + 1, j + 2)) for j in range(start, start + count, 3)]


def cmd_locate(a):
    rib, rpos, _, _ = load(a.ref, a.pos_stride)
    tib, tpos, _, _ = load(a.target, a.pos_stride)
    count, start = (int(x) for x in a.range.split("@"))
    T = tri_keys(tib, tpos, start, count)
    where = {}
    for i, k in enumerate(T):
        where.setdefault(k, i)
    for name, c, s in parts_from_ini(a.ref):
        R = set(tri_keys(rib, rpos, s, c))
        idx = sorted(where[k] for k in R if k in where)
        if not idx:
            continue
        contiguous = idx[-1] - idx[0] + 1 == len(idx)
        cover = len(idx) / max(len(R), 1)
        print(f"{name:10} found {len(idx)}/{len(R)} tris ({cover:.0%}) "
              f"-> drawindexed = {len(idx) * 3}, {start + idx[0] * 3}, 0"
              + ("" if contiguous else "   !! NOT contiguous - cannot toggle by range"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pos-stride", type=int, default=12)
    ap.add_argument("--tc-stride", type=int, default=16)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("list"); p.add_argument("mod"); p.set_defaults(f=cmd_list)
    p = sp.add_parser("render"); p.add_argument("mod"); p.add_argument("out")
    p.add_argument("--parts", nargs="*"); p.add_argument("--view", default="front", choices=["front", "side"])
    p.set_defaults(f=cmd_render)
    p = sp.add_parser("locate"); p.add_argument("ref"); p.add_argument("target")
    p.add_argument("--range", required=True); p.set_defaults(f=cmd_locate)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
