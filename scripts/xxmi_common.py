"""Shared helpers for the xxmi-mod-fixer scripts.

Stdlib only. Works on Windows, Linux (incl. Steam Deck / Proton prefixes) and macOS.
All ini writes preserve the original line-ending style and encoding (UTF-8, optional BOM)
and always create a backup next to the file before changing it.
"""
from __future__ import annotations

import os
import re
import shutil
import struct
import sys
from dataclasses import dataclass, field

# Windows consoles often default to cp1252 and crash on CJK mod names.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass

BACKSLASH = "\\"  # avoid "\L..." escape headaches when building $\Namespace\var strings

HEX8 = re.compile(r"^[0-9a-f]{8}$")


# --------------------------------------------------------------------------- ini io
@dataclass
class IniText:
    path: str
    text: str            # normalised to "\n"
    crlf: bool
    bom: bool

    @classmethod
    def load(cls, path: str) -> "IniText":
        raw = open(path, "rb").read()
        bom = raw.startswith(b"\xef\xbb\xbf")
        if bom:
            raw = raw[3:]
        try:
            s = raw.decode("utf-8")
        except UnicodeDecodeError:
            s = raw.decode("gbk", errors="replace")  # many CN mods ship GBK comments
        crlf = s.count("\r\n") > s.count("\n") / 2
        return cls(path, s.replace("\r\n", "\n"), crlf, bom)

    def save(self, backup_suffix: str, dry_run: bool = False) -> str | None:
        out = self.text.replace("\n", "\r\n") if self.crlf else self.text
        data = (b"\xef\xbb\xbf" if self.bom else b"") + out.encode("utf-8")
        if dry_run:
            return None
        bak = self.path + backup_suffix
        if not os.path.exists(bak):          # never overwrite an older backup
            shutil.copy2(self.path, bak)
        with open(self.path, "wb") as f:
            f.write(data)
        return bak


SECTION_RE = re.compile(r"^\[([^\]\n]+)\][ \t]*$", re.M)


def sections(text: str):
    """Yield (name, start, end, body) for every [Section] in normalised text."""
    marks = list(SECTION_RE.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        yield m.group(1), m.start(), end, text[m.start():end]


def section_hash(body: str) -> str | None:
    m = re.search(r"^\s*hash\s*=\s*([0-9a-fA-F]{8,16})\s*$", body, re.M)
    return m.group(1).lower() if m else None


def resource_files(text: str) -> dict[str, str]:
    """ResourceName -> filename for every [Resource...] section."""
    out = {}
    for name, _, _, body in sections(text):
        if name.lower().startswith("resource"):
            m = re.search(r"^\s*filename\s*=\s*(.+?)\s*$", body, re.M)
            if m:
                out[name] = m.group(1)
    return out


def t_hash_from_filename(fn: str) -> str | None:
    """WWMI-Tools style 'Components-0-1 t=3ebe428b.dds' -> '3ebe428b'."""
    m = re.search(r"t=([0-9a-f]{8})", fn)
    return m.group(1) if m else None


def all_hashes(text: str) -> set[str]:
    return {h.lower() for h in re.findall(r"^\s*hash\s*=\s*([0-9a-fA-F]{8,16})\s*$", text, re.M)}


def find_mod_inis(root: str) -> list[str]:
    """All active .ini files under root (skips DISABLED*, backups and IMM caches)."""
    res = []
    for dp, dns, fns in os.walk(root, followlinks=True):
        dns[:] = [d for d in dns if not d.upper().startswith("DISABLED")]
        for fn in fns:
            if fn.lower().endswith(".ini") and not fn.upper().startswith("DISABLED"):
                res.append(os.path.join(dp, fn))
    return sorted(res)


# --------------------------------------------------------------------------- dds
DXGI_NAMES = {
    2: "R32G32B32A32_FLOAT", 10: "R16G16B16A16_FLOAT", 24: "R10G10B10A2_UNORM",
    28: "R8G8B8A8_UNORM", 29: "R8G8B8A8_UNORM_SRGB", 61: "R8_UNORM",
    71: "BC1_UNORM", 72: "BC1_UNORM_SRGB", 74: "BC2_UNORM", 75: "BC2_UNORM_SRGB",
    77: "BC3_UNORM", 78: "BC3_UNORM_SRGB", 80: "BC4_UNORM", 81: "BC4_SNORM",
    83: "BC5_UNORM", 84: "BC5_SNORM", 87: "B8G8R8A8_UNORM", 91: "B8G8R8A8_UNORM_SRGB",
    95: "BC6H_UF16", 96: "BC6H_SF16", 98: "BC7_UNORM", 99: "BC7_UNORM_SRGB",
}
FOURCC = {b"DXT1": "BC1_UNORM", b"DXT3": "BC2_UNORM", b"DXT5": "BC3_UNORM",
          b"ATI1": "BC4_UNORM", b"BC4U": "BC4_UNORM", b"ATI2": "BC5_UNORM", b"BC5U": "BC5_UNORM"}


@dataclass
class DdsInfo:
    width: int
    height: int
    mips: int
    fmt: str
    dxgi: int | None = None


def dds_info(path: str) -> DdsInfo | None:
    with open(path, "rb") as f:
        b = f.read(148)
    if len(b) < 128 or b[:4] != b"DDS ":
        return None
    h, w = struct.unpack("<II", b[12:20])
    mips = max(1, struct.unpack("<I", b[28:32])[0])
    fcc = b[84:88]
    if fcc == b"DX10" and len(b) >= 132:
        d = struct.unpack("<I", b[128:132])[0]
        return DdsInfo(w, h, mips, DXGI_NAMES.get(d, f"DXGI_{d}"), d)
    return DdsInfo(w, h, mips, FOURCC.get(fcc, fcc.decode("latin1", "replace") or "RGB"))


# --------------------------------------------------------------------------- frame dumps
@dataclass
class Slot:
    slot: int
    hash: str | None
    orig_hash: str | None = None
    dhash: str | None = None
    fmt: str | None = None


@dataclass
class Draw:
    id: str
    index_count: int | None = None
    start_index: int | None = None
    vs: str | None = None
    ps: str | None = None
    ib: str | None = None
    vb: dict[int, str] = field(default_factory=dict)
    ps_t: dict[int, Slot] = field(default_factory=dict)


_SLOT_RE = re.compile(r"^\s+(\d+): (?:view=\S+ )?resource=\S+ hash=([0-9a-f]{8})"
                      r"(?: orig_hash=([0-9a-f]{8}))?(?: dhash=([0-9a-f]{16}))?")


def parse_dump_log(log_path: str, wanted: set[str] | None = None) -> dict[str, Draw]:
    """Parse a 3DMigoto/XXMI FrameAnalysis log.txt.

    Returns draw-id -> Draw with index range, shader hashes, IB/VB hashes and every
    ps-t slot (hash, orig_hash after streaming updates, dHash).  `wanted` limits
    parsing to a set of draw ids (much faster on 500 MB logs).
    """
    draws: dict[str, Draw] = {}
    cur_call = None
    cur: Draw | None = None
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line[:6].isdigit() and line[6:7] == " ":
                did = line[:6]
                if wanted is not None and did not in wanted:
                    cur = None
                    continue
                cur = draws.setdefault(did, Draw(did))
                body = line[7:]
                cur_call = body.split("(", 1)[0]
                if cur_call == "DrawIndexed":
                    m = re.search(r"IndexCount:(\d+), StartIndexLocation:(\d+)", body)
                    if m:
                        cur.index_count, cur.start_index = int(m.group(1)), int(m.group(2))
                elif cur_call == "VSSetShader":
                    m = re.search(r"hash=([0-9a-f]{16})", body)
                    cur.vs = m.group(1) if m else cur.vs
                elif cur_call == "PSSetShader":
                    m = re.search(r"hash=([0-9a-f]{16})", body)
                    cur.ps = m.group(1) if m else cur.ps
                elif cur_call == "IASetIndexBuffer":
                    m = re.search(r"hash=([0-9a-f]{8})", body)
                    cur.ib = m.group(1) if m else cur.ib
                elif "Dumping Texture2D" in body:
                    m = re.search(r"-ps-t(\d+)=?([0-9a-f]{8})?[^\\/]*\.dds -> .*?[\\/][0-9a-f]+-([A-Z0-9_]+)\.dds", body)
                    if m:
                        s = cur.ps_t.setdefault(int(m.group(1)), Slot(int(m.group(1)), m.group(2)))
                        s.fmt = m.group(3)
                continue
            if cur is None:
                continue
            m = _SLOT_RE.match(line)
            if not m:
                continue
            slot = int(m.group(1))
            if cur_call == "PSSetShaderResources":
                s = cur.ps_t.setdefault(slot, Slot(slot, m.group(2)))
                s.hash, s.orig_hash, s.dhash = m.group(2), m.group(3), m.group(4)
            elif cur_call == "IASetVertexBuffers":
                cur.vb[slot] = m.group(2)
    return draws


def draws_for_mesh(dump_dir: str, mesh_hash: str) -> set[str]:
    """Draw ids whose dumped filenames reference the mesh hash as ib= or vbN=."""
    pat = re.compile(r"^(\d{6})-(?:ib|vb\d+)=" + re.escape(mesh_hash.lower()))
    return {m.group(1) for fn in os.listdir(dump_dir) if (m := pat.match(fn))}


def latest_dump(game_dir: str) -> str | None:
    ds = [os.path.join(game_dir, d) for d in os.listdir(game_dir) if d.startswith("FrameAnalysis-")]
    return max(ds, key=os.path.getmtime) if ds else None
