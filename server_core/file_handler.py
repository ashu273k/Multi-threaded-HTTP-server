import os
from datetime import datetime
from server_core.utils import log

RESOURCE_DIR = os.path.join(os.path.dirname(__file__), "..", "resources")

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".txt": "application/octet-stream",
    ".png": "application/octet-stream",
    ".jpg": "application/octet-stream",
    ".jpeg": "application/octet-stream"
}

def get_file_response(path):
    """Serve a file from resources directory"""
    # Default to index.html if root is requested
    if path == "/":
        path = "/index.html"

    # Prevent directory traversal
    safe_path = os.path.normpath(os.path.join(RESOURCE_DIR, path.lstrip("/")))
    if not safe_path.startswith(os.path.abspath(RESOURCE_DIR)):
        return build_error_response(403, "Forbidden")

    if not os.path.exists(safe_path):
        return build_error_response(404, "Not Found")

    ext = os.path.splitext(safe_path)[1].lower()
    if ext not in CONTENT_TYPES:
        return build_error_response(415, "Unsupported Media Type")

    try:
        with open(safe_path, "rb") as f:
            body = f.read()

        headers = {
            "Content-Type": CONTENT_TYPES[ext],
            "Content-Length": str(len(body)),
            "Date": datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT"),
            "Server": "Multi-threaded HTTP Server"
        }

        # For binary downloads
        if CONTENT_TYPES[ext] == "application/octet-stream":
            filename = os.path.basename(safe_path)
            headers["Content-Disposition"] = f'attachment; filename="{filename}"'

        return (200, "OK", headers, body)

    except Exception as e:
        log(f"❌ Error reading file: {e}")
        return build_error_response(500, "Internal Server Error")

def build_error_response(code, message):
    """Generate error responses"""
    body = f"<h1>{code} {message}</h1>".encode("utf-8")
    headers = {
        "Content-Type": "text/html; charset=utf-8",
        "Content-Length": str(len(body)),
        "Date": datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT"),
        "Server": "Multi-threaded HTTP Server"
    }
    return (code, message, headers, body)
