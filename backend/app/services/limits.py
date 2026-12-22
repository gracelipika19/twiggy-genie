from collections import deque
from ipaddress import ip_address
from threading import Lock
from time import monotonic

from app.services.errors import ServiceError


class EvalLimiter:
    def __init__(self):
        self.history = {}
        self.lock = Lock()
        self.last_cleanup = 0

    def check(self, forwarded: str, peer: str):
        # Only the last proxy-appended hop is trusted on Render.
        try:
            client = str(ip_address(forwarded.rsplit(",", 1)[-1].strip()))
        except ValueError:
            client = peer
        with self.lock:
            now = monotonic()
            if now - self.last_cleanup >= 60:
                self.history = {k: v for k, v in self.history.items() if v[-1] > now - 60}
                self.last_cleanup = now
            times = self.history.setdefault(client, deque())
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= 60:
                raise ServiceError("RATE_LIMITED", "Too many requests. Try again in a minute.", 429)
            times.append(now)


eval_limiter = EvalLimiter()
