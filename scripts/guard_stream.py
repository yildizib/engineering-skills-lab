"""Bounded in-memory stream counting, not evidence about subprocess traffic.

The supported source is exactly io.BytesIO: no network, custom stream, native
retry, or external process is observed. A caller must not use this counter to
settle a subprocess reservation.
"""

import io


class BoundedCounter:
    def __init__(self, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError("Invalid byte limit")
        self.limit = limit
        self.transferred = 0
        self.incomplete = False

    def consume(self, source, chunk_size=65536):
        """Count actual reads over multiple fixture streams without exceeding limit."""
        if type(source) is not io.BytesIO:
            raise ValueError("Only in-memory fixture streams are supported")
        if type(chunk_size) is not int or chunk_size <= 0:
            raise ValueError("Invalid chunk size")
        if self.incomplete:
            raise ValueError("Incomplete counter cannot be resumed as complete")
        try:
            while source.tell() < source.getbuffer().nbytes:
                remaining = self.limit - self.transferred
                if remaining == 0:
                    self.incomplete = True
                    return False
                chunk = source.read(min(remaining, chunk_size))
                self.transferred += len(chunk)
                if not chunk:
                    self.incomplete = True
                    return False
            return True
        except BaseException:
            self.incomplete = True
            raise
