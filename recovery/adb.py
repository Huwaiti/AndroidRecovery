"""غلاف ADB: بحث تلقائي، تحميل platform-tools، أخطاء واضحة."""
import os
import shlex
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from typing import List, Optional, Tuple

from .config import LIST_TIMEOUT, PULL_TIMEOUT, base_dir


class AdbError(Exception):
    pass


def _exe() -> str:
    return "adb.exe" if os.name == "nt" else "adb"


def find_adb() -> Optional[str]:
    local = os.path.join(base_dir(), "platform-tools", _exe())
    if os.path.isfile(local):
        return local
    found = shutil.which("adb")
    if found:
        return found
    for env in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        root = os.environ.get(env)
        if root:
            p = os.path.join(root, "platform-tools", _exe())
            if os.path.isfile(p):
                return p
    return None


def download_adb(log=print) -> Optional[str]:
    if os.name == "nt":
        plat = "windows"
    elif sys.platform == "darwin":
        plat = "darwin"
    else:
        plat = "linux"
    url = f"https://dl.google.com/android/repository/platform-tools-latest-{plat}.zip"
    dest = base_dir()
    zpath = os.path.join(dest, "platform-tools.zip")
    try:
        log("جاري تحميل ADB الرسمي من Google ...")
        urllib.request.urlretrieve(url, zpath)
        with zipfile.ZipFile(zpath) as z:
            z.extractall(dest)
        os.remove(zpath)
    except Exception as e:  # noqa: BLE001
        log(f"فشل تحميل ADB: {e}")
        return None
    path = find_adb()
    if path and os.name != "nt":
        os.chmod(path, 0o755)
    return path


class Adb:
    def __init__(self, path: str, serial: Optional[str] = None):
        self.path = path
        self.serial = serial

    def _kwargs(self) -> dict:
        return {"creationflags": 0x08000000} if os.name == "nt" else {}

    def run(self, args: List[str], timeout: int = 60, use_serial: bool = True) -> Tuple[int, str, str]:
        cmd = [self.path]
        if use_serial and self.serial:
            cmd += ["-s", self.serial]
        try:
            p = subprocess.run(cmd + args, capture_output=True, timeout=timeout, **self._kwargs())
        except subprocess.TimeoutExpired:
            return 124, "", "timeout"
        except OSError as e:
            raise AdbError(str(e)) from e
        return (
            p.returncode,
            p.stdout.decode("utf-8", "ignore"),
            p.stderr.decode("utf-8", "ignore"),
        )

    def start_server(self) -> None:
        self.run(["start-server"], timeout=30, use_serial=False)

    def devices(self) -> List[Tuple[str, str, str]]:
        """[(serial, state, model)]"""
        self.start_server()
        _, out, _ = self.run(["devices", "-l"], timeout=30, use_serial=False)
        result = []
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) < 2:
                continue
            model = next((x.split(":", 1)[1] for x in parts if x.startswith("model:")), "")
            result.append((parts[0], parts[1], model))
        return result

    def shell(self, cmd: str, timeout: int = 120) -> Tuple[int, str, str]:
        return self.run(["shell", cmd], timeout=timeout)

    def find_files(self, root: str, name_patterns=None, max_bytes: Optional[int] = None) -> List[str]:
        cmd = f"find {shlex.quote(root)} -type f"
        if max_bytes:
            cmd += f" -size -{int(max_bytes)}c"
        if name_patterns:
            conds = " -o ".join(f"-iname {shlex.quote(p)}" for p in name_patterns)
            cmd += f" \\( {conds} \\)"
        cmd += " 2>/dev/null"
        _, out, _ = self.shell(cmd, timeout=LIST_TIMEOUT)
        return [l.rstrip("\r") for l in out.split("\n") if l.strip()]

    def path_exists(self, remote: str) -> bool:
        rc, out, _ = self.shell(f"[ -e {shlex.quote(remote)} ] && echo yes", timeout=30)
        return "yes" in out

    def pull(self, remote: str, local: str, timeout: int = PULL_TIMEOUT) -> bool:
        rc, _, _ = self.run(["pull", remote, local], timeout=timeout)
        return rc == 0 and os.path.exists(local)
