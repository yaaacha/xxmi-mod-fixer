#!/usr/bin/env python3
"""List every draw of one mesh in a FrameAnalysis dump, with its texture slots.

Usage:
  python dump_draws.py <FrameAnalysis-dir> <mesh_hash> [--json out.json]

<mesh_hash> is the hash the mod's [TextureOverrideComponentN] sections use
(WWMI: usually the VB/IB hash written as `hash = 5432f939`).

Prints one line per draw:
  draw | IndexCount@StartIndex | ps shader | t<slot>=hash[<orig>]{dhash}:format ...
Collapse by (StartIndex, ps) to see the material layout of every component.
A slot shown with orig_hash means the texture was updated after creation
(streaming) -> its hash is NOT stable; use the dHash instead.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import draws_for_mesh, parse_dump_log  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dump_dir")
    ap.add_argument("mesh_hash")
    ap.add_argument("--json", help="write machine-readable result here")
    a = ap.parse_args()

    ids = draws_for_mesh(a.dump_dir, a.mesh_hash)
    if not ids:
        sys.exit(f"No draw references {a.mesh_hash}. Wrong hash, wrong dump, or the mesh hash changed "
                 f"(game update) - list ib=/vb0= hashes of draws near the character to find the new one.")
    draws = parse_dump_log(os.path.join(a.dump_dir, "log.txt"), wanted=ids)
    rows = []
    for did in sorted(draws):
        d = draws[did]
        if d.index_count is None:
            continue
        slots = []
        for k in sorted(d.ps_t):
            s = d.ps_t[k]
            txt = f"t{k}={s.hash or '-'}"
            if s.orig_hash:
                txt += f"[{s.orig_hash}]"
            if s.dhash and s.dhash != "0" * 16:
                txt += "{" + s.dhash + "}"
            if s.fmt:
                txt += ":" + s.fmt
            slots.append(txt)
        print(f"{did} | {d.index_count}@{d.start_index} | ps={d.ps} | " + " ".join(slots))
        rows.append({"draw": did, "index_count": d.index_count, "start_index": d.start_index,
                     "ps": d.ps, "vs": d.vs,
                     "ps_t": {k: vars(v) for k, v in d.ps_t.items()}})
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
