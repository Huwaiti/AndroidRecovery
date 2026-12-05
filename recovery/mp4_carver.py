"""نحت الفيديو عبر قراءة أحجام الصناديق (ftyp / moov / mdat)."""

VALID_BOXES = {
    b"ftyp", b"moov", b"mdat", b"free", b"skip", b"wide", b"uuid",
    b"moof", b"mfra", b"pdin", b"meta", b"sidx", b"styp",
}


def mp4_end(mm, start: int, size: int, max_size: int) -> int:
    """يرجع نهاية الملف أو -1 إذا لم يكن فيديو سليماً وكاملاً."""
    pos = start
    seen = set()
    while pos + 8 <= size and pos - start <= max_size:
        box_size = int.from_bytes(mm[pos:pos + 4], "big")
        box_type = bytes(mm[pos + 4:pos + 8])
        if box_type not in VALID_BOXES:
            break
        header = 8
        if box_size == 1:
            if pos + 16 > size:
                break
            box_size = int.from_bytes(mm[pos + 8:pos + 16], "big")
            header = 16
        elif box_size == 0:
            break
        if box_size < header or pos + box_size > size:
            return -1  # صندوق مقطوع = فيديو غير مكتمل
        if not seen and box_type != b"ftyp":
            return -1
        seen.add(box_type)
        pos += box_size
    if {b"ftyp", b"moov", b"mdat"} <= seen:
        return pos
    return -1
