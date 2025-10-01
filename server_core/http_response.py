# server_core/http_response.py
import datetime

STATUS_MESSAGES = {
    200: "OK",
    201: "Created",
    400: "Bad Request",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    415: "Unsupported Media Type",
    500: "Internal Server Error",
    503: "Service Unavailable"
}

SERVER_NAME = "Multi-threaded HTTP Server"

def http_date():
    # RFC 7231 format
    now = datetime.datetime.utcnow()
    return now.strftime("%a, %d %b %Y %H:%M:%S GMT")

def build_headers_dict(base=None):
    headers = {}
    if base:
        headers.update(base)
    headers.setdefault("Date", http_date())
    headers.setdefault("Server", SERVER_NAME)
    return headers

def build_response_bytes(status_code, headers=None, body=b""):
    """
    Build full response bytes: status-line + headers + CRLF + body.
    headers: dict of header_name -> value (strings)
    body: bytes
    """
    reason = STATUS_MESSAGES.get(status_code, "OK")
    if headers is None:
        headers = {}
    # ensure content-length is present
    headers = dict(headers)
    headers.setdefault("Content-Length", str(len(body)))
    # build header block
    status_line = f"HTTP/1.1 {status_code} {reason}\r\n"
    header_lines = ""
    for k, v in headers.items():
        header_lines += f"{k}: {v}\r\n"
    return (status_line + header_lines + "\r\n").encode("iso-8859-1") + (body or b"")
