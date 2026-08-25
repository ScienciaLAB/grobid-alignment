"""Read selected members of a remote ZIP over HTTP range requests.

DocLayNet_core.zip is 30 GB and this machine has ~27 GB free, so the val split
is pulled out member-by-member instead of downloading the archive.
"""

import io
import os
import urllib.request

URL = (
    "https://codait-cos-dax.s3.us.cloud-object-storage.appdomain.cloud/"
    "dax-doclaynet/1.0.0/DocLayNet_core.zip"
)


class HTTPRangeFile(io.RawIOBase):
    """Minimal seekable file-like object backed by HTTP range requests."""

    def __init__(self, url, chunk_size=4 << 20, cache_budget=64):
        self.url = url
        self.chunk_size = chunk_size
        self._pos = 0
        self._chunks = {}
        self._order = []
        self._cache_budget = cache_budget
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=120) as r:
            self.size = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, offset, whence=os.SEEK_SET):
        if whence == os.SEEK_SET:
            self._pos = offset
        elif whence == os.SEEK_CUR:
            self._pos += offset
        else:
            self._pos = self.size + offset
        return self._pos

    def tell(self):
        return self._pos

    def _fetch(self, start, end):
        """Inclusive byte range, with retries — a 30 GB object over a long run."""
        last = None
        for attempt in range(5):
            try:
                req = urllib.request.Request(
                    self.url, headers={"Range": f"bytes={start}-{end}"}
                )
                with urllib.request.urlopen(req, timeout=300) as r:
                    return r.read()
            except Exception as e:  # noqa: BLE001 - retry any transport error
                last = e
        raise last

    def _chunk(self, idx):
        if idx not in self._chunks:
            start = idx * self.chunk_size
            end = min(start + self.chunk_size, self.size) - 1
            self._chunks[idx] = self._fetch(start, end)
            self._order.append(idx)
            while len(self._order) > self._cache_budget:
                self._chunks.pop(self._order.pop(0), None)
        return self._chunks[idx]

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self._pos
        n = min(n, self.size - self._pos)
        if n <= 0:
            return b""
        # Large reads bypass the chunk cache: one request, no cache churn.
        if n > self.chunk_size:
            data = self._fetch(self._pos, self._pos + n - 1)
            self._pos += len(data)
            return data
        out = bytearray()
        while len(out) < n:
            idx = self._pos // self.chunk_size
            off = self._pos % self.chunk_size
            chunk = self._chunk(idx)
            take = chunk[off : off + (n - len(out))]
            if not take:
                break
            out += take
            self._pos += len(take)
        return bytes(out)
