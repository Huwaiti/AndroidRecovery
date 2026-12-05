"""نقطة الدخول.
   python main.py              -> الواجهة الرسومية (على الكمبيوتر)
   python main.py scan         -> فحص عبر الطرفية
   python main.py carve ملف..  -> نحت ملفات محلية (يعمل في Termux للتجربة)
"""
import argparse
import os
import sys
import threading

from recovery.config import APP_NAME, DEFAULT_OUTPUT, VERSION


def cmd_carve(args) -> int:
    from recovery.carver import carve_file
    from recovery.dedupe import Dedupe

    os.makedirs(args.out, exist_ok=True)
    dd = Dedupe()
    total = 0
    for p in args.files:
        n = carve_file(p, args.out, dd)
        print(f"{p}: {n} ملف")
        total += n
    print(f"المجموع الفريد: {total} | مكرر متجاهل: {dd.duplicates} | المجلد: {os.path.abspath(args.out)}")
    return 0


def cmd_scan(args) -> int:
    from recovery.adb import Adb, download_adb, find_adb
    from recovery.scanner import Options, Scanner
    from recovery.utils import make_logger

    path = find_adb() or download_adb()
    if not path:
        print("ADB غير متوفر.")
        return 1
    adb = Adb(path)
    devs = [d for d in adb.devices() if d[1] == "device"]
    if not devs:
        print("لا يوجد جهاز متصل ومصرّح.")
        return 1
    adb.serial = args.serial or devs[0][0]
    os.makedirs(args.out, exist_ok=True)
    log = make_logger(os.path.join(args.out, "log.txt"))
    opts = Options(output_dir=args.out, whatsapp_db=args.wa_db, keep_raw_cache=args.keep_raw)
    stop = threading.Event()
    try:
        Scanner(adb, opts, log, None, stop).run()
    except KeyboardInterrupt:
        stop.set()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=f"{APP_NAME} v{VERSION}")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="الواجهة الرسومية")
    s = sub.add_parser("scan", help="فحص عبر الطرفية")
    s.add_argument("--out", default=DEFAULT_OUTPUT)
    s.add_argument("--serial")
    s.add_argument("--wa-db", action="store_true")
    s.add_argument("--keep-raw", action="store_true")
    c = sub.add_parser("carve", help="نحت ملفات محلية")
    c.add_argument("files", nargs="+")
    c.add_argument("--out", default=DEFAULT_OUTPUT)
    args = ap.parse_args()

    if args.cmd == "carve":
        return cmd_carve(args)
    if args.cmd == "scan":
        return cmd_scan(args)
    try:
        from recovery.gui import run_gui
    except ImportError:
        print("tkinter غير متوفر هنا (مثل Termux). استخدم: python main.py scan أو carve")
        return 1
    run_gui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
