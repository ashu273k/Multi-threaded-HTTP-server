"""Simple bounded thread pool for request handling."""

from __future__ import annotations

import queue
import threading
import time
from typing import Callable, Any, Tuple

from .utils import log

Task = Tuple[Callable[..., Any], tuple, dict, float]


class ThreadPool:
    def __init__(self, max_workers: int, max_queue: int) -> None:
        self.max_workers = max_workers
        self._tasks: "queue.Queue[Task]" = queue.Queue(maxsize=max_queue)
        self._shutdown = threading.Event()
        self._workers = [
            threading.Thread(target=self._worker_loop, name=f"Worker-{i+1}", daemon=True)
            for i in range(max_workers)
        ]
        for thread in self._workers:
            thread.start()

    def submit(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> bool:
        if self._shutdown.is_set():
            return False
        try:
            self._tasks.put_nowait((func, args, kwargs, time.time()))
            return True
        except queue.Full:
            return False

    def _worker_loop(self) -> None:
        while not self._shutdown.is_set():
            try:
                func, args, kwargs, enqueued_at = self._tasks.get(timeout=0.5)
            except queue.Empty:
                continue
            wait_ms = int((time.time() - enqueued_at) * 1000)
            log(f"Dequeued connection task (wait {wait_ms} ms)")
            try:
                func(*args, **kwargs)
            except Exception as exc:  # pragma: no cover - defensive logging
                log(f"Task raised exception: {exc}")
            finally:
                self._tasks.task_done()

    def queue_size(self) -> int:
        return self._tasks.qsize()

    def stop(self) -> None:
        self._shutdown.set()
        while True:
            try:
                self._tasks.get_nowait()
                self._tasks.task_done()
            except queue.Empty:
                break
        for thread in self._workers:
            thread.join(timeout=0.5)
