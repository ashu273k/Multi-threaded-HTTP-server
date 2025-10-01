import socket
from server_core.config import HOST, PORT
from server_core.utils import log
from server_core.file_handler import get_file_response

def handle_client(client_socket, client_addr):
    request = client_socket.recv(8192).decode("utf-8", errors="ignore")
    log(f"📩 Request from {client_addr}:\n{request}")

    # Parse request line
    try:
        request_line = request.splitlines()[0]
        method, path, version = request_line.split()
    except Exception:
        method, path, version = "GET", "/", "HTTP/1.1"

    if method != "GET":
        status_code, reason, headers, body = (405, "Method Not Allowed",
                                              {"Content-Type": "text/html"}, 
                                              b"<h1>405 Method Not Allowed</h1>")
    else:
        status_code, reason, headers, body = get_file_response(path)

    # Build response
    response = f"HTTP/1.1 {status_code} {reason}\r\n"
    for k, v in headers.items():
        response += f"{k}: {v}\r\n"
    response += "\r\n"
    client_socket.sendall(response.encode("utf-8") + body)
    client_socket.close()

def start_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)

    log(f"✅ Server running on http://{HOST}:{PORT}")

    while True:
        client_socket, client_addr = server_socket.accept()
        log(f"🔗 Connection from {client_addr}")
        handle_client(client_socket, client_addr)

if __name__ == "__main__":
    start_server()
