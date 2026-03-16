"""
checksum.py
Utilities for computing file checksums — no UI dependency.
"""

import hashlib
from pathlib import Path


class ImageChecksum:
    """Computes and caches checksums for an image file."""

    CHUNK_SIZE = 65_536  # 64 KB — avoids loading large files entirely into RAM

    def __init__(self):
        self._md5: str = ""

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def compute(self, path: str) -> str:
        """
        Compute the MD5 hash of the file at *path*.
        Returns the lowercase hex digest string and caches it on self.
        """
        h = hashlib.md5()
        with open(Path(path), "rb") as f:
            while chunk := f.read(self.CHUNK_SIZE):
                h.update(chunk)
        self._md5 = h.hexdigest()
        return self._md5

    @property
    def value(self) -> str:
        """Return the last computed MD5, or an empty string if none yet."""
        return self._md5

    def clear(self) -> None:
        """Reset the cached value."""
        self._md5 = ""
