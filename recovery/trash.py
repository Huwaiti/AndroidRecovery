"""استرجاع ملفات .trashed-* و .pending-* ومجلدات السلة المعروفة."""
import os
import re

from .adb import Adb
from .config import KNOWN_TRASH_DIRS, REMOTE_ROOT, TRASH_NAME_PATTERNS, TRASH_PREFIX_REGEX
from .dedupe import Dedupe
from .utils import unique_path

_PREFIX = re.compile(TRASH_PREFIX_REGEX)


def restore_trash(adb: Adb, out_root: str, dedupe: Dedupe, log, stop=None, progress=None) -> int:
    target = os.path.join(out_root, "Trashed_Restored")
    os.makedirs(target, exist_ok=True)

    remotes = adb.find_files(REMOTE_ROOT, TRASH_NAME_PATTERNS)
    for d in KNOWN_TRASH_DIRS:
        remotes += adb.find_files(d)
    remotes = list(dict.fromkeys(remotes))
    log(f"عدد ملفات السلة المكتشفة: {len(remotes)}")

    restored = 0
    for i, remote in enumerate(remotes, 1):
        if stop is not None and stop.is_set():
            break
        name = _PREFIX.sub("", os.path.basename(remote)) or "file"
        local = unique_path(target, name)
        if adb.pull(remote, local):
            try:
                if not dedupe.add(Dedupe.file_hash(local)):
                    os.remove(local)
                    continue
            except OSError:
                pass
            restored += 1
        else:
            log(f"تعذر سحب: {remote}")
        if progress:
            progress(i / max(len(remotes), 1))
    return restored
