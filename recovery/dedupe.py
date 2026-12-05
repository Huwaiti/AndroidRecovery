"""منع التكرار ببصمة SHA-256."""
import hashlib
import threading


class Dedupe:
    def __init__(self):
        self._seen = set()
        self._lock = threading.Lock()
        self._counter = 0
        self.duplicates = 0

    def add(self, digest: str) -> bool:
        """True إذا كانت البصمة جديدة."""
        with self._lock:
            if digest in self._seen:
                self.duplicates += 1
                return False
            self._seen.add(digest)
            return True

    def next_id(self) -> int:
        with self._lock:
            self._counter += 1
            return self._counter

    def __len__(self) -> int:
        return len(self._seen)

    @staticmethod
    def file_hash(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        return h.hexdigest()
