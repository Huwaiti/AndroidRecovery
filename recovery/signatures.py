"""توقيعات الملفات للنحت. أضف صيغة جديدة بسطر واحد."""
from dataclasses import dataclass
from typing import Optional

MB = 1024 * 1024


@dataclass(frozen=True)
class Sig:
    ext: str
    folder: str
    kind: str                      # footer | webp | mp4
    header: bytes
    footer: bytes = b""
    max_size: int = 10 * MB
    min_size: int = 4096           # تجاهل الأيقونات الصغيرة التالفة
    lead: int = 0                  # بايتات قبل الـ header تنتمي للملف (mp4 = 4)
    allowed_next: Optional[bytes] = None  # بايتات مسموحة بعد الـ header مباشرة


SIGNATURES = [
    Sig("jpg", "Images", "footer", b"\xff\xd8\xff", b"\xff\xd9", 15 * MB, 4096,
        allowed_next=bytes(range(0xE0, 0xF0)) + b"\xdb"),
    Sig("png", "Images", "footer", b"\x89PNG\r\n\x1a\n", b"IEND\xaeB`\x82", 20 * MB, 4096),
    Sig("gif", "Images", "footer", b"GIF89a", b"\x00;", 8 * MB, 4096),
    Sig("gif", "Images", "footer", b"GIF87a", b"\x00;", 8 * MB, 4096),
    Sig("webp", "Images", "webp", b"RIFF", max_size=20 * MB, min_size=4096),
    Sig("pdf", "Documents", "footer", b"%PDF-", b"%%EOF", 50 * MB, 2048),
    Sig("mp4", "Videos", "mp4", b"ftyp", max_size=400 * MB, min_size=50 * 1024, lead=4),
]
