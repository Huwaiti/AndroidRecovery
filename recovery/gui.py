"""الواجهة الرسومية (tkinter) - تعمل على الكمبيوتر فقط."""
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from .adb import Adb, download_adb, find_adb
from .config import APP_NAME, DEFAULT_OUTPUT, VERSION
from .scanner import Options, Scanner
from .utils import make_logger, open_folder


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title(f"{APP_NAME} v{VERSION} (بدون روت)")
        root.geometry("760x600")
        self.q: "queue.Queue" = queue.Queue()
        self.stop = threading.Event()
        self.worker = None
        self.device_map = {}

        self.var_trash = tk.BooleanVar(value=True)
        self.var_cache = tk.BooleanVar(value=True)
        self.var_status = tk.BooleanVar(value=True)
        self.var_wadb = tk.BooleanVar(value=False)
        self.var_raw = tk.BooleanVar(value=False)
        self.var_out = tk.StringVar(value=os.path.abspath(DEFAULT_OUTPUT))
        self.var_device = tk.StringVar()

        self._build()
        self.root.after(100, self._poll)
        self.refresh_devices()

    # ---------- بناء الواجهة ----------
    def _build(self):
        pad = {"padx": 8, "pady": 4}
        f1 = ttk.LabelFrame(self.root, text="الجهاز")
        f1.pack(fill="x", **pad)
        self.cmb = ttk.Combobox(f1, textvariable=self.var_device, state="readonly", width=55)
        self.cmb.pack(side="left", padx=6, pady=6)
        ttk.Button(f1, text="تحديث", command=self.refresh_devices).pack(side="left", padx=4)

        f2 = ttk.LabelFrame(self.root, text="الخيارات")
        f2.pack(fill="x", **pad)
        for text, var in (("استرجاع ملفات السلة (.trashed)", self.var_trash),
                          ("فحص الكاش والمصغرات ونحت الصور/PDF/الفيديو", self.var_cache),
                          ("سحب حالات واتساب (Statuses)", self.var_status),
                          ("سحب قواعد بيانات واتساب (مشفّرة)", self.var_wadb),
                          ("الاحتفاظ بملفات الكاش الخام", self.var_raw)):
            ttk.Checkbutton(f2, text=text, variable=var).pack(anchor="w", padx=8)

        f3 = ttk.LabelFrame(self.root, text="مجلد الحفظ")
        f3.pack(fill="x", **pad)
        ttk.Entry(f3, textvariable=self.var_out, width=60).pack(side="left", padx=6, pady=6)
        ttk.Button(f3, text="اختيار", command=self.choose_out).pack(side="left")

        f4 = ttk.Frame(self.root)
        f4.pack(fill="x", **pad)
        self.btn_start = ttk.Button(f4, text="ابدأ الفحص والاستعادة", command=self.start)
        self.btn_start.pack(side="left", padx=4)
        self.btn_stop = ttk.Button(f4, text="إيقاف", command=self.stop_scan, state="disabled")
        self.btn_stop.pack(side="left", padx=4)
        ttk.Button(f4, text="فتح المجلد", command=lambda: open_folder(self.var_out.get())).pack(side="left", padx=4)

        self.bar = ttk.Progressbar(self.root, maximum=100)
        self.bar.pack(fill="x", **pad)
        self.lbl = ttk.Label(self.root, text="جاهز")
        self.lbl.pack(anchor="w", padx=10)

        self.box = scrolledtext.ScrolledText(self.root, height=14)
        self.box.pack(fill="both", expand=True, **pad)

    # ---------- مساعدة ----------
    def ui_log(self, line: str):
        self.q.put(("log", line))

    def _poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                kind = item[0]
                if kind == "log":
                    self.box.insert(tk.END, item[1] + "\n")
                    self.box.see(tk.END)
                elif kind == "progress":
                    self.bar["value"] = item[1] * 100
                    if item[2]:
                        self.lbl["text"] = item[2]
                elif kind == "devices":
                    self._set_devices(item[1])
                elif kind == "done":
                    self._finish(item[1])
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def choose_out(self):
        d = filedialog.askdirectory()
        if d:
            self.var_out.set(d)

    # ---------- الأجهزة ----------
    def refresh_devices(self):
        threading.Thread(target=self._devices_worker, daemon=True).start()

    def _devices_worker(self):
        path = find_adb()
        if not path:
            path = download_adb(self.ui_log)
        if not path:
            self.ui_log("ADB غير متوفر. ضع مجلد platform-tools بجانب البرنامج أو ثبّته.")
            self.q.put(("devices", []))
            return
        try:
            self.q.put(("devices", Adb(path).devices()))
        except Exception as e:  # noqa: BLE001
            self.ui_log(f"خطأ ADB: {e}")
            self.q.put(("devices", []))

    def _set_devices(self, devices):
        self.device_map = {}
        names = []
        for serial, state, model in devices:
            label = f"{serial} — {model or 'جهاز'} [{state}]"
            names.append(label)
            self.device_map[label] = (serial, state)
        self.cmb["values"] = names
        if names:
            self.cmb.current(0)
            serial, state = self.device_map[names[0]]
            if state == "unauthorized":
                self.ui_log("[!] وافق على نافذة تصحيح USB على شاشة الهاتف ثم اضغط تحديث.")
            elif state != "device":
                self.ui_log(f"[!] حالة الجهاز: {state}")
            else:
                self.ui_log("[+] الجهاز متصل وجاهز.")
        else:
            self.var_device.set("")
            self.ui_log("[-] لا يوجد هاتف متصل. فعّل تصحيح USB ووصّل الكابل.")

    # ---------- التشغيل ----------
    def start(self):
        sel = self.device_map.get(self.var_device.get())
        if not sel or sel[1] != "device":
            messagebox.showwarning(APP_NAME, "اختر جهازاً متصلاً ومصرّحاً أولاً.")
            return
        path = find_adb()
        if not path:
            messagebox.showerror(APP_NAME, "ADB غير موجود.")
            return
        opts = Options(
            output_dir=self.var_out.get(),
            restore_trash=self.var_trash.get(),
            scan_cache=self.var_cache.get(),
            whatsapp_statuses=self.var_status.get(),
            whatsapp_db=self.var_wadb.get(),
            keep_raw_cache=self.var_raw.get(),
        )
        os.makedirs(opts.output_dir, exist_ok=True)
        log = make_logger(os.path.join(opts.output_dir, "log.txt"), self.ui_log)
        self.stop.clear()
        self.btn_start["state"] = "disabled"
        self.btn_stop["state"] = "normal"

        def work():
            try:
                sc = Scanner(Adb(path, sel[0]), opts, log,
                             lambda p, t: self.q.put(("progress", p, t)), self.stop)
                stats = sc.run()
            except Exception as e:  # noqa: BLE001
                log(f"خطأ غير متوقع: {e}")
                stats = {}
            self.q.put(("done", stats))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def stop_scan(self):
        self.stop.set()
        self.ui_log("جاري الإيقاف بعد إنهاء الملف الحالي ...")

    def _finish(self, stats):
        self.btn_start["state"] = "normal"
        self.btn_stop["state"] = "disabled"
        if stats:
            self.ui_log(f"[✓] انتهى: سلة={stats['trash']} | منحوت فريد={stats['carved']} "
                        f"| مكرر={stats['duplicates_skipped']}")
            self.ui_log(f"المجلد: {os.path.abspath(self.var_out.get())}")


def run_gui():
    root = tk.Tk()
    App(root)
    root.mainloop()
