"""Configuration constants for the multi-threaded HTTP server assignment."""

from __future__ import annotations

import os

# Default network configuration (overridable via CLI arguments in ``server.py``)
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
DEFAULT_MAX_THREADS = 10

# Thread pool queue length and socket listen backlog
MAX_QUEUE = 100
BACKLOG = 50

# Connection persistence
KEEP_ALIVE_TIMEOUT = 30  # seconds
KEEP_ALIVE_MAX_REQUESTS = 100

# Request limits
MAX_REQUEST_BYTES = 8192

# Filesystem paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESOURCES_DIR = os.path.join(PROJECT_ROOT, "resources")
UPLOADS_DIR = os.path.join(RESOURCES_DIR, "uploads")

# Ensure uploads directory exists at import time
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Server identity and supported content types
SERVER_NAME = "Multi-threaded HTTP Server"
HTML_EXT = ".html"
ALLOWED_BINARY_EXTS = {".png", ".jpg", ".jpeg", ".txt"}

__all__ = [
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "DEFAULT_MAX_THREADS",
    "MAX_QUEUE",
    "BACKLOG",
    "KEEP_ALIVE_TIMEOUT",
    "KEEP_ALIVE_MAX_REQUESTS",
    "MAX_REQUEST_BYTES",
    "RESOURCES_DIR",
    "UPLOADS_DIR",
    "SERVER_NAME",
    "HTML_EXT",
    "ALLOWED_BINARY_EXTS",
]
