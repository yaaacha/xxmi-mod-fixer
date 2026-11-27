#!/usr/bin/env python3
"""Add XXMI dHash texture filters to a WWMI-style mod.ini.

Why: textures that stream (overworld) get re-uploaded, so their 3DMigoto hash changes
between sessions; `hash =` overrides then silently miss.  The dHash (perceptual image
hash, XXMI-Libs >= 1.3.2, logged as `dhash=` in FrameAnalysis log.txt) stays identical
in menu and overworld.  Filters match on it.

What it does (idempotent; skips files that already contain SnapshotInitialTextures):
  1. For every game hash you pass, finds the override section already handling it
     (hash = H) and takes its first `this = Resource` as the replacement texture.
  2. Writes  [FilterFix_H] match_dhash / match_format / match_confidence  sections.
  3. Inserts into [CommandListTriggerResourceOverrides] (after the CheckTextureOverride
     lines):   run = SnapshotInitialTextures  +  ps-t[FilterFix_H] = ref Resource
  4. Inserts  run = RestoreInitialTextures  into [CommandListCleanupSharedResources].
If the ini lacks those two command lists (non-WWMI-Tools layout) it prints the snippet
to paste before/after the drawindexed lines instead of guessing.

Usage:
  python add_dhash_filters.py mod.ini [more.ini] --dump <FrameAnalysis dir> \
      --hashes H1 H2 ...   [--confidence 0.90] [--min-bits 12] [--dry-run]

--min-bits skips textures whose dHash has fewer set bits than this (near-solid masks /
flat images match too many things). Hashes not found in the dump log are skipped.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import IniText, parse_dump_log, section_hash, sections  # noqa: E402


def dhash_table(dump_dir, hashes):
    want = set(hashes)
    out = {}
    for d in parse_dump_log(os.path.join(dump_dir, "log.txt")).values():
        for s in d.ps_t.values():
            for h in (s.hash, s.orig_hash):
                if h in want and s.dhash and s.dhash != "0" * 16:
                    prev = out.get(h, (None, None))
                    out[h] = (s.dhash, s.fmt or prev[1])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inis", nargs="+")
    ap.add_argument("--dump", required=True)
    ap.add_argument("--hashes", nargs="+", required=True)
    ap.add_argument("--confidence", default="0.90")
    ap.add_argument("--min-bits", type=int, default=12)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    table = dhash_table(a.dump, [h.lower() for h in a.hashes])
    for h in a.hashes:
        if h.lower() not in table:
            print(f"  (no dHash for {h} in dump - skipped)")
    for path in a.inis:
        ini = IniText.load(path)
        t = ini.text
        if "SnapshotInitialTextures" in t:
            print(f"{path}: already has dHash filters, skipped")
            continue
        owner = {}
        for name, _, _, body in sections(t):
            if name.lower().startswith("textureoverride"):
                h = section_hash(body)
                m = re.search(r"\bthis\s*=\s*(?:ref\s+)?(\w+)", body)
                if h and m and h not in owner:
                    owner[h] = m.group(1)
        assign, filters = [], []
        for h, (dh, fmt) in table.items():
            if h not in owner:
                continue
            if bin(int(dh, 16)).count("1") < a.min_bits:
                print(f"  {h}: dHash {dh} too flat, skipped")
                continue
            assign.append(f"ps-t[FilterFix_{h}] = ref {owner[h]}")
            f = f"[FilterFix_{h}]\nmatch_dhash = {dh}\n"
            if fmt:
                f += f"match_format = {fmt}\n"
            filters.append(f + f"match_confidence = {a.confidence}")
        if not assign:
            print(f"{path}: none of the hashes are overridden here")
            continue
        snap = "run = SnapshotInitialTextures\n" + "\n".join(assign) + "\n"
        trig = re.search(r"^\[CommandListTriggerResourceOverrides\]\n(?:[^\[\n].*\n|\n)*", t, re.M)
        clean = re.search(r"^\[CommandListCleanupSharedResources\]\n", t, re.M)
        if not trig or not clean:
            print(f"{path}: no WWMI-Tools command lists. Paste manually inside each component, "
                  f"right before its drawindexed lines:\n{snap}...drawindexed...\nrun = RestoreInitialTextures\n"
                  + "\n\n".join(filters))
            continue
        block = trig.group(0).rstrip("\n") + "\n; xxmi-mod-fixer: dHash filters (stable across streaming)\n" + snap + "\n"
        t = t[:trig.start()] + block + t[trig.end():]
        clean = re.search(r"^\[CommandListCleanupSharedResources\]\n", t, re.M)
        t = t[:clean.end()] + "run = RestoreInitialTextures\n" + t[clean.end():]
        t = t.rstrip("\n") + "\n\n; ---- xxmi-mod-fixer: dHash filters (XXMI-Libs >= 1.3.2) ----\n\n" + "\n\n".join(filters) + "\n"
        ini.text = t
        bak = ini.save(".bak_before_dhash", a.dry_run)
        print(f"{path}: {len(filters)} filters" + (f", backup {bak}" if bak else " (dry run)"))


if __name__ == "__main__":
    main()
