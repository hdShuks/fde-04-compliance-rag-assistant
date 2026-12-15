"""Minimal tracing, metrics and an audit log. Swap for OpenTelemetry + Prometheus in production."""
from __future__ import annotations

import json
import threading
import time
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self.counters: dict[str, float] = defaultdict(float)
        self.latency_ms: dict[str, list[float]] = defaultdict(list)

    def inc(self, name: str, by: float = 1) -> None:
        with self._lock:
            self.counters[name] += by

    def observe(self, name: str, ms: float) -> None:
        with self._lock:
            self.latency_ms[name].append(ms)

    def prometheus(self) -> str:
        lines = []
        for k, v in sorted(self.counters.items()):
            lines.append(f"rag_{k}_total {v}")
        for k, vals in sorted(self.latency_ms.items()):
            if vals:
                s = sorted(vals)
                lines.append(f'rag_{k}_ms{{quantile="0.5"}} {s[len(s) // 2]:.2f}')
                lines.append(f'rag_{k}_ms{{quantile="0.95"}} {s[min(len(s) - 1, int(len(s) * 0.95))]:.2f}')
        return "\n".join(lines) + "\n"


class Trace:
    def __init__(self, metrics: Metrics):
        self.metrics, self.spans = metrics, []

    @contextmanager
    def span(self, name: str):
        start = time.perf_counter()
        try:
            yield
        finally:
            ms = (time.perf_counter() - start) * 1000
            self.spans.append({"name": name, "ms": round(ms, 2)})
            self.metrics.observe(name, ms)


class AuditLog:
    def __init__(self, path: str | Path | None):
        self.path = Path(path) if path else None
        self.records: list[dict] = []

    def write(self, record: dict) -> None:
        record = {"at": datetime.now(timezone.utc).isoformat(), **record}
        self.records.append(record)
        if self.path:
            with self.path.open("a") as f:
                f.write(json.dumps(record) + "\n")
