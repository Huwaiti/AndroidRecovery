"""كل الإعدادات في مكان واحد - عدّل هنا بسهولة من Termux."""
import os
import sys

APP_NAME = "Android Deep Recovery"
VERSION = "2.0.0"

DEFAULT_OUTPUT = "Recovered_Pro"
REMOTE_ROOT = "/sdcard"

# ملفات أندرويد المخفية (سلة المحذوفات + التحميلات المعلقة)
TRASH_PREFIX_REGEX = r"^\.(trashed|pending)-\d+-"
TRASH_NAME_PATTERNS = [".trashed-*", ".pending-*"]

# مجلدات سلة معروفة حسب الشركة (سامسونج / شاومي / أوبو ...)
KNOWN_TRASH_DIRS = [
    "/sdcard/.Trash",
    "/sdcard/.trash",
    "/sdcard/Android/.Trash",
    "/sdcard/DCIM/.Trash",
    "/sdcard/Pictures/.Trash",
    "/sdcard/MIUI/Gallery/cloud/.trashBin",
    "/sdcard/.gallery_trash",
]

# ملفات الكاش التي قد تحتوي صوراً/مستندات
CACHE_PATTERNS = ["*thumbdata*", "*.cache", "*.tmp", "*.exo", "*.thumb", "*.cnt"]
# مجلدات المصغرات: كل ملفاتها تُفحص
EXTRA_CACHE_DIRS = [
    "/sdcard/DCIM/.thumbnails",
    "/sdcard/Pictures/.thumbnails",
    "/sdcard/.thumbnails",
]
# تجاهل ملفات الكاش الأكبر من هذا الحجم (بايت) لتفادي السحب البطيء
MAX_CACHE_BYTES = 500 * 1024 * 1024

# واتساب
WHATSAPP_STATUS_DIRS = [
    "/sdcard/Android/media/com.whatsapp/WhatsApp/Media/.Statuses",
    "/sdcard/WhatsApp/Media/.Statuses",
]
WHATSAPP_DB_DIRS = [
    "/sdcard/Android/media/com.whatsapp/WhatsApp/Databases",
    "/sdcard/WhatsApp/Databases",
]

PULL_TIMEOUT = 900
LIST_TIMEOUT = 300


def base_dir() -> str:
    """مجلد البرنامج (بجانب exe عند التجميع)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
