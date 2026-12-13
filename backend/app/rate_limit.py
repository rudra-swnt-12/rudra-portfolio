"""In-memory limits. They reset when the process restarts."""

import time
from collections import defaultdict, deque

DAY = 86_400


class RateLimiter:
    def __init__(self, per_minute: int, per_day: int, global_per_day: int, clock=time.monotonic):
        self.per_minute, self.per_day, self.global_per_day = per_minute, per_day, global_per_day
        self.clock = clock
        self.by_ip: dict[str, deque[float]] = defaultdict(deque)
        self.everyone: deque[float] = deque()

    def check(self, ip: str) -> str | None:
        """Record a request and return None, or return why it was refused."""
        now = self.clock()
        while self.everyone and now - self.everyone[0] >= DAY:
            self.everyone.popleft()
        if len(self.everyone) >= self.global_per_day:
            return "quota"
        hits = self.by_ip[ip]
        while hits and now - hits[0] >= DAY:
            hits.popleft()
        if len(hits) >= self.per_day or sum(now - t < 60 for t in hits) >= self.per_minute:
            return "rate_limited"
        hits.append(now)
        self.everyone.append(now)
        return None
