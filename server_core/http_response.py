"""HTTP response construction helpers."""

from __future__ import annotations

from email.utils import formatdate
from typing import Dict, Optional

from .config import SERVER_NAME, KEEP_ALIVE_TIMEOUT, KEEP_ALIVE_MAX_REQUESTS

STATUS_TEXT = {
    200: "OK",
    201: "Created",
    400: "Bad Request",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    415: "Unsupported Media Type",
    500: "Internal Server Error",
    503: "Service Unavailable",
}


def _base_headers(content_length: int, keep_alive: bool, remaining: int) -> Dict[str, str]:
    headers = {
        "Date": formatdate(usegmt=True),
        "Server": SERVER_NAME,
        "Content-Length": str(content_length),
        "Connection": "keep-alive" if keep_alive else "close",
    }
    if keep_alive:
        headers["Keep-Alive"] = f"timeout={KEEP_ALIVE_TIMEOUT}, max={remaining}"
    return headers


def build_response(status: int, headers: Optional[Dict[str, str]], body: bytes, keep_alive: bool, remaining: int) -> bytes:
    reason = STATUS_TEXT.get(status, "OK")
    hdrs = _base_headers(len(body), keep_alive, remaining)
    if headers:
        hdrs.update(headers)
    header_block = "\r\n".join([f"HTTP/1.1 {status} {reason}"] + [f"{k}: {v}" for k, v in hdrs.items()])
    return (header_block + "\r\n\r\n").encode("utf-8") + body


def build_head_only(status: int, headers: Optional[Dict[str, str]], content_length: int, keep_alive: bool, remaining: int) -> bytes:
    reason = STATUS_TEXT.get(status, "OK")
    hdrs = _base_headers(content_length, keep_alive, remaining)
    if headers:
        hdrs.update(headers)
    header_block = "\r\n".join([f"HTTP/1.1 {status} {reason}"] + [f"{k}: {v}" for k, v in hdrs.items()])
    return (header_block + "\r\n\r\n").encode("utf-8")
