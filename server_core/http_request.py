# server_core/http_request.py
import socket
from urllib.parse import unquote

MAX_HEADER_BYTES = 8192  # per assignment

def parse_raw_request(raw_bytes):
    """
    Parse bytes from socket (headers + possibly some body bytes).
    Returns: dict with keys: method, path, version, headers (dict), body (bytes)
    Raises ValueError for malformed requests.
    """
    if not raw_bytes:
        raise ValueError("Empty request")

    # limit to MAX_HEADER_BYTES for headers parsing
    if len(raw_bytes) > MAX_HEADER_BYTES:
        raw_bytes = raw_bytes[:MAX_HEADER_BYTES]

    # split headers and body
    parts = raw_bytes.split(b"\r\n\r\n", 1)
    if len(parts) == 1:
        header_block = parts[0]
        body = b""
    else:
        header_block, body = parts

    try:
        header_text = header_block.decode("iso-8859-1")
    except Exception:
        raise ValueError("Unable to decode headers")

    lines = header_text.split("\r\n")
    if len(lines) == 0:
        raise ValueError("Malformed request")

    # request line
    request_line = lines[0].strip()
    tokens = request_line.split(" ")
    if len(tokens) != 3:
        raise ValueError("Malformed request line")
    method, raw_path, version = tokens
    method = method.upper()
    # unquote URL path (do not join query string)
    path = unquote(raw_path.split("?", 1)[0])

    # parse headers (case-insensitive keys)
    headers = {}
    for line in lines[1:]:
        if not line:
            continue
        if ":" not in line:
            # ignore malformed header lines
            continue
        k, v = line.split(":", 1)
        headers[k.strip().lower()] = v.strip()

    # If Content-Length present and body incomplete, caller should read rest from socket
    content_length = int(headers.get("content-length", "0"))
    # body may already contain some bytes; caller must ensure full body is read
    return {
        "method": method,
        "path": path,
        "version": version,
        "headers": headers,
        "body": body,
        "content_length": content_length
    }


def read_full_request(sock):
    """
    Read from socket until headers are complete and then read body according to Content-Length.
    Returns the parsed request dict (same as parse_raw_request).
    """
    sock.settimeout(30)  # connection timeout for this read
    data = b""
    try:
        while b"\r\n\r\n" not in data and len(data) < MAX_HEADER_BYTES:
            chunk = sock.recv(1024)
            if not chunk:
                break
            data += chunk
    except socket.timeout:
        return None

    if not data:
        return None

    parsed = parse_raw_request(data)
    # if content-length > len(body) we need to read the rest
    to_read = parsed["content_length"] - len(parsed["body"])
    while to_read > 0:
        more = sock.recv(min(4096, to
