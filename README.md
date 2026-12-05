# Android Deep Recovery v2.0 (بدون روت)

استرجاع عميق من هاتف أندرويد عبر ADB من الكمبيوتر، بدون روت.

## ماذا يفعل؟
1. استرجاع ملفات `.trashed-*` و`.pending-*` ومجلدات سلة سامسونج/شاومي بأسمائها الأصلية.
2. سحب ملفات الكاش والمصغرات (thumbdata, .cache, .tmp, .exo, DCIM/.thumbnails) ونحت JPG / PNG / GIF / WEBP / PDF / MP4.
3. منع التكرار ببصمة SHA-256.
4. سحب حالات واتساب (Statuses) واختيارياً قواعد البيانات (مشفّرة).
5. تقرير `report.txt` وسجل `log.txt` في مجلد الحفظ.

## هيكل الملفات (15 ملفاً)
- main.py - نقطة الدخول (واجهة / scan / carve)
- requirements.txt - للبناء فقط
- README.md
- .github/workflows/build.yml - بناء exe تلقائي على GitHub
- recovery/__init__.py
- recovery/config.py - كل الإعدادات (مسارات، أنماط الكاش، حدود الحجم)
- recovery/utils.py - أسماء آمنة، سجل، فتح مجلد
- recovery/dedupe.py - منع التكرار
- recovery/adb.py - غلاف ADB + تحميل platform-tools تلقائياً
- recovery/signatures.py - توقيعات الصيغ (أضف صيغة بسطر)
- recovery/mp4_carver.py - نحت الفيديو بتحليل الصناديق
- recovery/carver.py - محرك النحت (mmap)
- recovery/trash.py - استرجاع السلة
- recovery/scanner.py - منسّق المراحل والتقرير
- recovery/gui.py - الواجهة

## في Termux (تعديل وتجربة)
```
pkg install python unzip
unzip AndroidRecovery.zip && cd AndroidRecovery
python main.py carve ملف_كاش.bin --out out     # تجربة المحرك بدون ADB
```
tkinter غير متوفر في Termux، فالواجهة تعمل على الكمبيوتر فقط.

## على الكمبيوتر
1. ثبّت Python 3.10+ (مع tcl/tk) وفعّل تصحيح USB في الهاتف ووافق على نافذة التصريح.
2. `python main.py` (الواجهة) أو `python main.py scan --out Recovered_Pro`.
3. ADB: إن لم يوجد، يحمّله البرنامج تلقائياً من Google بجانب البرنامج.

## بناء exe
ارفع المجلد إلى GitHub (فرع main) ثم نزّل AndroidRecovery.exe من Actions > Artifacts.

## حدود صادقة (بدون روت)
- لا يمكن قراءة القطاعات الخام للذاكرة (/dev/block) بدون روت.
- المحذوف نهائياً من الذاكرة الداخلية المشفّرة لا يُستعاد؛ المتاح هو السلة والكاش والمصغرات.
- أندرويد 11+ قد يمنع الوصول لبعض مجلدات Android/data، وسيتم تجاوزها بصمت.
- JPEG: النحت يقف عند أول FFD9، وقد تُقتطع صورة تحوي مصغّرة مضمّنة.
- الفيديو يُستخرج فقط إذا كان كاملاً (ftyp+moov+mdat).
