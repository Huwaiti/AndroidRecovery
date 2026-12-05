"""محرك النحت: يقرأ الملف عبر mmap (لا يحمّله كله في الذاكرة)."""
import hashlib
import mmap
import os
from typing import Optional

from .dedupe import Dedupe
from .mp4_carver import mp4_end
from .signatures import SIGNATURES, Sig

BLOCK = 8 * 1024 * 1024


def _hash_range(mm, a: int, b: int) -> str:
    h = hashlib.sha256()
    pos = a
    while pos < b:
        e = min(pos + BLOCK, b)
        h.update(mm[pos:e])
        pos = e
    return h.hexdigest()


def _write_range(mm, a: int, b: int, path: str) -> None:
    with open(path, "wb") as out:
        pos = a
        while pos < b:
            e = min(pos + BLOCK, b)
            out.write(mm[pos:e])
            pos = e


def _find_end(mm, sig: Sig, start: int, idx: int, size: int) -> int:
    if sig.kind == "footer":
        limit = min(size, start + sig.max_size)
        e = mm.find(sig.footer, idx + len(sig.header), limit)
        return -1 if e == -1 else e + len(sig.footer)
    if sig.kind == "webp":
        if idx + 12 > size or bytes(mm[idx + 8:idx + 12]) != b"WEBP":
            return -1
        total = int.from_bytes(mm[idx + 4:idx + 8], "little") + 8
        if total > sig.max_size or idx + total > size:
            return -1
        return idx + total
    if sig.kind == "mp4":
        return mp4_end(mm, start, size, sig.max_size)
    return -1


def carve_file(path: str, out_root: str, dedupe: Dedupe, stop=None) -> int:
    """ينحت كل الصيغ من ملف واحد ويرجع عدد الملفات الجديدة."""
    try:
        size = os.path.getsize(path)
    except OSError:
        return 0
    if size < 512:
        return 0
    found = 0
    with open(path, "rb") as f:
        try:
            mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        except (ValueError, OSError):
            return 0
        with mm:
            for sig in SIGNATURES:
                pos = 0
                while not (stop is not None and stop.is_set()):
                    idx = mm.find(sig.header, pos)
                    if idx == -1:
                        break
                    start = idx - sig.lead
                    nxt = idx + len(sig.header)
                    if start < 0:
                        pos = nxt
                        continue
                    if sig.allowed_next is not None:
                        if nxt >= size or mm[nxt] not in sig.allowed_next:
                            pos = nxt
                            continue
                    end = _find_end(mm, sig, start, idx, size)
                    if end == -1:
                        pos = nxt
                        continue
                    pos = end
                    if end - start < sig.min_size:
                        continue
                    if not dedupe.add(_hash_range(mm, start, end)):
                        continue
                    folder = os.path.join(out_root, sig.folder)
                    os.makedirs(folder, exist_ok=True)
                    name = f"{sig.ext}_{dedupe.next_id():05d}.{sig.ext}"
                    _write_range(mm, start, end, os.path.join(folder, name))
                    found += 1
    return found
