"""دوال مساعدة: أسماء آمنة، مسارات فريدة، سجل، فتح مجلد."""
import os
import re
import subprocess
import sys
import time

_INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_name(name: str) -> str:
    name = _INVALID.sub("_", name).strip(" .")
    return (name or "file")[:150]


def unique_path(folder: str, name: str) -> str:
    os.makedirs(folder, exist_ok=True)
    name = safe_name(name)
    base, ext = os.path.splitext(name)
    path = os.path.join(folder, name)
    n = 1
    while os.path.exists(path):
        path = os.path.join(folder, f"{base}_{n}{ext}")
        n += 1
    return path


def human_size(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def open_folder(path: str) -> None:
    path = os.path.abspath(path)
    if not os.path.isdir(path):
        return
    if os.name == "nt":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def make_logger(log_file=None, callback=None):
    """يرجع دالة log تكتب في الملف وفي الواجهة/الطرفية."""

    def log(msg: str) -> None:
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        if log_file:
            try:
                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except OSError:
                pass
        (callback or print)(line)

    return log
