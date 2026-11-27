#!/usr/bin/env python3
"""Print size / mip count / DXGI format of .dds files (stdlib only).

Usage: python dds_info.py <file or folder> [...]
Useful to spot resolution mismatches (mod 4096 vs game 2048 => different hash) and
slot roles (BC7_UNORM_SRGB diffuse, BC7_UNORM normal/light, BC1 masks).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import dds_info  # noqa: E402

paths = []
for p in sys.argv[1:] or ["."]:
    if os.path.isdir(p):
        paths += [os.path.join(p, f) for f in sorted(os.listdir(p)) if f.lower().endswith(".dds")]
    else:
        paths.append(p)
for p in paths:
    i = dds_info(p)
    print(f"{os.path.basename(p)[:70]:70} " + (f"{i.width}x{i.height} mips={i.mips} {i.fmt}" if i else "not a DDS"))
