#!/usr/bin/env python3
"""Teach a mod.ini new game hashes without touching its original sections.

For every pair OLD -> NEW:
  * if the ini has a [TextureOverride...] section with `hash = OLD`, that whole section
    (including any if/else toggle logic, $wet flags, etc.) is duplicated with `hash = NEW`;
  * otherwise, if a [Resource...] filename carries `t=OLD`, a minimal override
    `this = ThatResource` (wrapped in `if $object_detected` when the ini defines it) is added.
Existing hashes are never duplicated, original sections are never edited, a backup
`<ini><suffix>` is written once, and line endings / BOM / encoding are preserved.

Mesh hashes (the `hash =` of [TextureOverrideComponentN] / IB / VB sections) are
*replaced* in place with --mesh OLD:NEW, because a mesh can only have one hash.

Usage:
  python add_hash_aliases.py mod.ini [mod2.ini ...] \
      --pair NEW:OLD [--pair NEW:OLD ...]       # game-hash : hash-the-mod-already-knows
      --map-file map.txt                         # "OLD NEW1 NEW2 ..." and "REPLACE OLD NEW" lines
      --mesh OLD:NEW                             # replace mesh/IB hash
      --tag menu                                 # label used in new section names
      --dry-run
"""
import argparse
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xxmi_common import IniText, all_hashes, resource_files, section_hash, sections, t_hash_from_filename  # noqa: E402


def load_pairs(a):
    m = defaultdict(set)  # old -> {new}
    for p in a.pair or []:
        new, old = p.lower().split(":")
        m[old].add(new)
    if a.map_file:
        for line in open(a.map_file, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and parts[0] != "REPLACE":
                for n in parts[1:]:
                    m[parts[0].lower()].add(n.lower())
            elif len(parts) == 3 and parts[0] == "REPLACE":
                a.mesh = (a.mesh or []) + [f"{parts[1]}:{parts[2]}"]
    return m


def process(path, pairs, mesh, tag, dry):
    ini = IniText.load(path)
    t = ini.text
    n_mesh = 0
    for mp in mesh or []:
        old, new = mp.lower().split(":")
        t, k = re.subn(r"(^\s*hash\s*=\s*)" + old + r"(\s*)$", r"\g<1>" + new + r"\g<2>", t, flags=re.M | re.I)
        n_mesh += k
    have = all_hashes(t)
    by_hash = defaultdict(list)
    for name, _, _, body in sections(t):
        if name.lower().startswith("textureoverride") and "component" not in name.lower():
            h = section_hash(body)
            if h:
                by_hash[h].append((name, body))
    res_by_t = {}
    for rname, fn in resource_files(t).items():
        th = t_hash_from_filename(fn)
        if th:
            res_by_t.setdefault(th, rname)
    gated = "$object_detected" in t
    added, missing = [], []
    for old, news in sorted(pairs.items()):
        for new in sorted(news):
            if new in have:
                continue
            if by_hash.get(old):
                name, body = by_hash[old][0]
                body = body.rstrip("\n").replace(f"[{name}]", f"[{name}_{tag}_{new}]", 1)
                body = re.sub(r"^(\s*hash\s*=\s*)" + old, r"\g<1>" + new, body, count=1, flags=re.M | re.I)
                added.append(body)
            elif old in res_by_t:
                r = res_by_t[old]
                inner = f"this = {r}"
                if gated:
                    inner = f"if $object_detected\n    this = {r}\nendif"
                added.append(f"[TextureOverride_{tag}_{new}]\nhash = {new}\nmatch_priority = 0\n{inner}")
            else:
                missing.append(old)
                continue
            have.add(new)
    if added:
        t = t.rstrip("\n") + f"\n\n; ---- xxmi-mod-fixer: {tag} hash aliases ----\n\n" + "\n\n".join(added) + "\n"
    if added or n_mesh:
        ini.text = t
        bak = ini.save(f".bak_before_{tag}", dry)
    else:
        bak = None
    print(f"{path}\n  mesh replaced: {n_mesh}  aliases added: {len(added)}"
          + (f"  backup: {bak}" if bak else "") + ("  (dry run)" if dry else ""))
    if missing:
        print("  not in this mod (skipped): " + " ".join(sorted(set(missing))))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inis", nargs="+")
    ap.add_argument("--pair", action="append")
    ap.add_argument("--map-file")
    ap.add_argument("--mesh", action="append")
    ap.add_argument("--tag", default="fix")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    pairs = load_pairs(a)
    if not pairs and not a.mesh:
        sys.exit("nothing to do: give --pair, --map-file or --mesh")
    for p in a.inis:
        process(p, pairs, a.mesh, re.sub(r"\W", "_", a.tag), a.dry_run)


if __name__ == "__main__":
    main()
