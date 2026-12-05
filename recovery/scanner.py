"""منسّق الفحص: سلة المحذوفات ← الكاش ← واتساب ← تقرير."""
import os
import shutil
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from .adb import Adb
from .carver import carve_file
from .config import (CACHE_PATTERNS, EXTRA_CACHE_DIRS, MAX_CACHE_BYTES, REMOTE_ROOT,
                     WHATSAPP_DB_DIRS, WHATSAPP_STATUS_DIRS)
from .dedupe import Dedupe
from .trash import restore_trash


@dataclass
class Options:
    output_dir: str
    restore_trash: bool = True
    scan_cache: bool = True
    whatsapp_statuses: bool = True
    whatsapp_db: bool = False
    keep_raw_cache: bool = False


class Scanner:
    def __init__(self, adb: Adb, opts: Options, log: Callable[[str], None],
                 progress: Optional[Callable[[float, str], None]] = None,
                 stop: Optional[threading.Event] = None):
        self.adb = adb
        self.opts = opts
        self.log = log
        self.progress = progress or (lambda p, t: None)
        self.stop = stop or threading.Event()
        self.dedupe = Dedupe()
        self.stats = {"trash": 0, "cache_files": 0, "carved": 0, "whatsapp": 0}

    def _stopped(self) -> bool:
        return self.stop.is_set()

    def run(self) -> dict:
        t0 = time.time()
        out = os.path.abspath(self.opts.output_dir)
        os.makedirs(out, exist_ok=True)
        steps = [s for s, on in (("trash", self.opts.restore_trash),
                                 ("cache", self.opts.scan_cache),
                                 ("wa", self.opts.whatsapp_statuses or self.opts.whatsapp_db)) if on]
        total = max(len(steps), 1)

        def phase(idx):
            return lambda frac: self.progress((idx + frac) / total, "")

        idx = 0
        if self.opts.restore_trash and not self._stopped():
            self.log("[المرحلة] استرجاع ملفات السلة المخفية ...")
            self.progress(idx / total, "السلة")
            self.stats["trash"] = restore_trash(self.adb, out, self.dedupe, self.log,
                                                self.stop, phase(idx))
            self.log(f"تم استرجاع {self.stats['trash']} ملف من السلة بأسمائها الأصلية.")
            idx += 1

        if self.opts.scan_cache and not self._stopped():
            self._scan_cache(out, idx, total)
            idx += 1

        if (self.opts.whatsapp_statuses or self.opts.whatsapp_db) and not self._stopped():
            self._whatsapp(out)
            idx += 1

        self.stats["carved"] = len(self.dedupe) - self.stats["trash"]
        self.stats["duplicates_skipped"] = self.dedupe.duplicates
        self.stats["seconds"] = round(time.time() - t0)
        self.stats["stopped"] = self._stopped()
        self._report(out)
        self.progress(1.0, "انتهى")
        return self.stats

    def _scan_cache(self, out: str, idx: int, total: int) -> None:
        self.log("[المرحلة] البحث عن ملفات الكاش والمصغرات ...")
        files = self.adb.find_files(REMOTE_ROOT, CACHE_PATTERNS, MAX_CACHE_BYTES)
        for d in EXTRA_CACHE_DIRS:
            files += self.adb.find_files(d)
        files = list(dict.fromkeys(files))
        self.stats["cache_files"] = len(files)
        self.log(f"عدد ملفات الكاش: {len(files)}")
        raw = os.path.join(out, "_Raw_Cache")
        os.makedirs(raw, exist_ok=True)
        carved = 0
        for i, remote in enumerate(files, 1):
            if self._stopped():
                break
            local = os.path.join(raw, f"cache_{i}.bin")
            if self.adb.pull(remote, local):
                carved += carve_file(local, out, self.dedupe, self.stop)
                if not self.opts.keep_raw_cache:
                    try:
                        os.remove(local)
                    except OSError:
                        pass
            self.progress((idx + i / max(len(files), 1)) / total, f"كاش {i}/{len(files)}")
        if not self.opts.keep_raw_cache:
            shutil.rmtree(raw, ignore_errors=True)
        self.log(f"تم نحت {carved} ملف فريد من الكاش.")

    def _whatsapp(self, out: str) -> None:
        base = os.path.join(out, "WhatsApp")
        if self.opts.whatsapp_statuses:
            for n, remote in enumerate(WHATSAPP_STATUS_DIRS, 1):
                if self.adb.path_exists(remote):
                    dest = os.path.join(base, f"Statuses_{n}")
                    os.makedirs(dest, exist_ok=True)
                    if self.adb.pull(remote + "/.", dest):
                        self.stats["whatsapp"] += 1
                        self.log(f"تم سحب حالات واتساب من {remote}")
        if self.opts.whatsapp_db:
            for n, remote in enumerate(WHATSAPP_DB_DIRS, 1):
                if self.adb.path_exists(remote):
                    dest = os.path.join(base, f"Databases_{n}")
                    os.makedirs(dest, exist_ok=True)
                    if self.adb.pull(remote + "/.", dest):
                        self.stats["whatsapp"] += 1
                        self.log(f"تم سحب قواعد واتساب (مشفّرة) من {remote}")

    def _report(self, out: str) -> None:
        s = self.stats
        lines = [
            "Android Deep Recovery - تقرير",
            f"ملفات السلة المسترجعة : {s['trash']}",
            f"ملفات الكاش المفحوصة  : {s['cache_files']}",
            f"ملفات منحوتة فريدة    : {s['carved']}",
            f"مكررات تم تجاهلها     : {s['duplicates_skipped']}",
            f"مجلدات واتساب         : {s['whatsapp']}",
            f"المدة (ثانية)         : {s['seconds']}",
            f"أُوقف يدوياً          : {s['stopped']}",
        ]
        try:
            with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except OSError:
            pass
