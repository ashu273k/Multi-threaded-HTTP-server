"""Utility helpers for the HTTP server."""

from __future__ import annotations

import sys
import threading
from datetime import datetime

__all__ = ["log"]

_log_lock = threading.Lock()

def log(message: str) -> None:
    """Thread-safe logging with timestamp and worker context."""
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    thread = threading.current_thread().name
    with _log_lock:
        sys.stdout.write(f"[{ts}] [{thread}] {message}\n")
        sys.stdout.flush()
