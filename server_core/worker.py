"""Connection worker handling HTTP requests with keep-alive support."""

from __future__ import annotations

import json
import os
import secrets
from datetime import datetime
from typing import Tuple

from .config import (
    RESOURCES_DIR,
    UPLOADS_DIR,
    HTML_EXT,
    ALLOWED_BINARY_EXTS,
    KEEP_ALIVE_MAX_REQUESTS,
    KEEP_ALIVE_TIMEOUT,
)
from .http_request import read_http_request
from .http_response import build_response, build_head_only
from .utils import log


def _gen_id(length: int = 6) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _is_path_safe(path: str) -> bool:
    if not path.startswith("/"):
        return False
    if ".." in path or path.startswith("//") or path.startswith("/.") or "/./" in path:
        return False
    return True


def _validate_host(headers: dict, server_host: str) -> Tuple[bool, str]:
    host_header = headers.get("host")
    if not host_header:
        return False, "missing"
    hostname = host_header.split(":", 1)[0]
    if hostname in {"localhost", "127.0.0.1", server_host}:
        return True, host_header
    return False, host_header


def _map_resource(path: str) -> str | None:
    if path == "/":
        path = "/index.html"
    candidate = os.path.normpath(os.path.join(RESOURCES_DIR, path.lstrip("/")))
    if not os.path.abspath(candidate).startswith(os.path.abspath(RESOURCES_DIR)):
        return None
    return candidate


def handle_connection(sock, client_addr, server_host: str, server_port: int) -> None:
    requests_handled = 0
    keep_alive = True
    try:
        while keep_alive and requests_handled < KEEP_ALIVE_MAX_REQUESTS:
            req = read_http_request(sock, timeout=KEEP_ALIVE_TIMEOUT)
            if req is None:
                break
            method = req["method"]
            path = req["path"]
            version = req["version"]
            headers = req["headers"]
            body = req["body"]
            requests_handled += 1

            log(f"Request: {method} {path} {version} from {client_addr}")

            connection_hdr = headers.get("connection", "").lower()
            if version == "HTTP/1.0":
                keep_alive = connection_hdr == "keep-alive"
            else:
                keep_alive = connection_hdr != "close"

            host_ok, host_value = _validate_host(headers, server_host)
            if host_value == "missing":
                resp = build_response(400, {"Content-Type": "text/plain"}, b"400 Bad Request: missing Host header", False, 0)
                sock.sendall(resp)
                log("Host validation failed: missing -> 400")
                break
            if not host_ok:
                resp = build_response(403, {"Content-Type": "text/plain"}, b"403 Forbidden: host mismatch", False, 0)
                sock.sendall(resp)
                log(f"Host validation failed ({host_value}) -> 403")
                break
            log(f"Host validation: {host_value} \u2713")

            if not _is_path_safe(path):
                resp = build_response(403, {"Content-Type": "text/plain"}, b"403 Forbidden", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                sock.sendall(resp)
                log("Rejected unsafe path -> 403")
                continue

            if method == "GET":
                full_path = _map_resource(path)
                if not full_path or not os.path.exists(full_path) or not os.path.isfile(full_path):
                    resp = build_response(404, {"Content-Type": "text/plain"}, b"404 Not Found", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log(f"File not found: {path} -> 404")
                    continue
                ext = os.path.splitext(full_path)[1].lower()
                if ext == HTML_EXT:
                    with open(full_path, "rb") as handle:
                        data = handle.read()
                    resp = build_response(200, {"Content-Type": "text/html; charset=utf-8"}, data, keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log(f"Served HTML {path} ({len(data)} bytes)")
                elif ext in ALLOWED_BINARY_EXTS:
                    size = os.path.getsize(full_path)
                    filename = os.path.basename(full_path)
                    header_bytes = build_head_only(
                        200,
                        {
                            "Content-Type": "application/octet-stream",
                            "Content-Disposition": f'attachment; filename="{filename}"',
                        },
                        content_length=size,
                        keep_alive=keep_alive,
                        remaining=KEEP_ALIVE_MAX_REQUESTS - requests_handled,
                    )
                    sock.sendall(header_bytes)
                    with open(full_path, "rb") as handle:
                        while True:
                            chunk = handle.read(8192)
                            if not chunk:
                                break
                            sock.sendall(chunk)
                    log(f"Sent binary file {filename} ({size} bytes)")
                else:
                    resp = build_response(415, {"Content-Type": "text/plain"}, b"415 Unsupported Media Type", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log(f"Unsupported extension {ext} -> 415")

            elif method == "POST":
                if path != "/upload":
                    resp = build_response(404, {"Content-Type": "text/plain"}, b"404 Not Found", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log("POST to invalid path -> 404")
                    continue
                content_type = headers.get("content-type", "")
                if not content_type.startswith("application/json"):
                    resp = build_response(415, {"Content-Type": "text/plain"}, b"415 Unsupported Media Type", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log("POST with non-JSON body -> 415")
                    continue
                try:
                    payload_text = body.decode("utf-8")
                    payload = json.loads(payload_text)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    resp = build_response(400, {"Content-Type": "text/plain"}, b"400 Bad Request: invalid JSON", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    log("Invalid JSON payload -> 400")
                    continue

                timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                filename = f"upload_{timestamp}_{_gen_id()}.json"
                dest = os.path.join(UPLOADS_DIR, filename)
                try:
                    with open(dest, "w", encoding="utf-8") as handle:
                        json.dump(payload, handle, indent=2)
                except OSError as exc:
                    log(f"Failed to write upload file: {exc}")
                    resp = build_response(500, {"Content-Type": "text/plain"}, b"500 Internal Server Error", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                    sock.sendall(resp)
                    continue

                response_body = json.dumps(
                    {
                        "status": "success",
                        "message": "File created successfully",
                        "filepath": f"/uploads/{filename}",
                    }
                ).encode("utf-8")
                resp = build_response(201, {"Content-Type": "application/json"}, response_body, keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                sock.sendall(resp)
                log(f"Stored upload {filename} -> 201")

            else:
                resp = build_response(405, {"Content-Type": "text/plain"}, b"405 Method Not Allowed", keep_alive, KEEP_ALIVE_MAX_REQUESTS - requests_handled)
                sock.sendall(resp)
                log(f"Unsupported method {method} -> 405")

            if not keep_alive:
                break

    except Exception as exc:  # pragma: no cover - catastrophic safety
        log(f"Worker exception: {exc}")
        try:
            sock.sendall(build_response(500, {"Content-Type": "text/plain"}, b"500 Internal Server Error", False, 0))
        except Exception:
            pass
    finally:
        try:
            sock.close()
        except Exception:
            pass
