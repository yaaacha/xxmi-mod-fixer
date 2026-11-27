#!/usr/bin/env python3
"""Derive an old-hash -> new-hash map from a sibling mod that already works.

Fixer tools (and WWMI Tools re-exports) usually keep the *original* hash in the
texture filename (`Components-0 t=347a41a2.dds`) while the override section uses
the *current* hash (`hash = 997e0a9a`) plus extra aliases (LOD / wet / injured).
That pairing is a verified mapping for the same character + game version.

Usage:
  python map_from_fixed_mod.py <working mod.ini> [--diff-backup <its .BAK>] [--out map.txt]

Prints lines "old new1 new2 ..." ; feed the file to add_hash_aliases.py --map-file.
--diff-backup also extracts direct hash replacements between the backup and the
fixed ini (e.g. mesh hash 0c33d628 -> 7e400733) and prints them as REPLACE lines.
"""
import argparse
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import IniText, resource_files, section_hash, sections, t_hash_from_filename  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ini")
    ap.add_argument("--diff-backup")
    ap.add_argument("--out")
    a = ap.parse_args()

    t = IniText.load(a.ini).text
    res = {name: t_hash_from_filename(fn) for name, fn in resource_files(t).items()}
    m = defaultdict(set)
    for name, _, _, body in sections(t):
        if not name.lower().startswith("textureoverride") or "component" in name.lower():
            continue
        h = section_hash(body)
        if not h:
            continue
        for r in re.findall(r"\bthis\s*=\s*(?:ref\s+)?(\w+)", body):
            old = res.get(r)
            if old:
                m[old].add(h)
    lines = [f"{old} " + " ".join(sorted(new)) for old, new in sorted(m.items())]
    if a.diff_backup:
        import difflib
        hl = lambda s: [h.lower() for h in re.findall(r"^\s*hash\s*=\s*(\w+)\s*$", s, re.M)]
        old_h, new_h = hl(IniText.load(a.diff_backup).text), hl(t)
        pairs = set()
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_h, new_h, autojunk=False).get_opcodes():
            if op == "replace" and i2 - i1 == j2 - j1:
                pairs.update(zip(old_h[i1:i2], new_h[j1:j2]))
        # hashes the fixer changed in place (mesh hash + any texture it re-pointed)
        lines += [f"REPLACE {o} {n}" for o, n in sorted(pairs)]
    out = "\n".join(lines)
    print(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(out + "\n")


if __name__ == "__main__":
    main()
