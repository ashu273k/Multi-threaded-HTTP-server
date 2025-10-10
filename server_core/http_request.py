"""HTTP request reading/parsing utilities."""

from __future__ import annotations

import socket
from typing import Optional, Dict, Any
from urllib.parse import unquote

from .config import MAX_REQUEST_BYTES

_CRLF = b"\r\n"
_HEADER_TERMINATOR = b"\r\n\r\n"


def _read_headers(sock: socket.socket, limit: int) -> Optional[bytes]:
    data = b""
    while _HEADER_TERMINATOR not in data and len(data) < limit:
        chunk = sock.recv(1024)
        if not chunk:
            break
        data += chunk
    if not data or _HEADER_TERMINATOR not in data:
        return None
    return data


def read_http_request(sock: socket.socket, timeout: int = 30) -> Optional[Dict[str, Any]]:
    """Read and parse a single HTTP request from the socket."""
    sock.settimeout(timeout)
    try:
        header_and_rest = _read_headers(sock, MAX_REQUEST_BYTES)
    except socket.timeout:
        return None
    except OSError:
        return None
    if header_and_rest is None:
        return None

    header_block, remainder = header_and_rest.split(_HEADER_TERMINATOR, 1)
    try:
        header_text = header_block.decode("iso-8859-1", errors="ignore")
    except UnicodeDecodeError:
        return None
    lines = header_text.split("\r\n")
    if not lines:
        return None

    request_line = lines[0]
    tokens = request_line.split()
    if len(tokens) != 3:
        return None
    method, raw_path, version = tokens
    method = method.upper()
    path = unquote(raw_path.split("?", 1)[0])

    headers: Dict[str, str] = {}
    for line in lines[1:]:
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        headers[key.strip().lower()] = value.strip()

    try:
        content_length = int(headers.get("content-length", "0") or 0)
    except ValueError:
        content_length = 0

    body = remainder
    to_read = content_length - len(body)
    while to_read > 0 and len(header_and_rest) + len(body) < MAX_REQUEST_BYTES:
        chunk = sock.recv(min(4096, to_read))
        if not chunk:
            break
        body += chunk
        to_read -= len(chunk)

    return {
        "method": method,
        "path": path,
        "version": version,
        "headers": headers,
        "body": body,
    }
