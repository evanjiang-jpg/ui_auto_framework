import argparse
import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


UI_HTML = """<!doctype html>
<html><body>
<h1>Mock Production</h1>
<form>
  <input id="username" name="username">
  <input id="password" name="password" type="password">
  <button id="loginBtn" type="button">Login</button>
</form>
<div class="welcome">Welcome</div>
</body></html>"""

ORDER_HTML = """<!doctype html>
<html><body><div class="orderList"><div class="orderItem">Mock Order</div></div></body></html>"""


class UiHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        body = UI_HTML if path in ("/", "/login") else ORDER_HTML if path == "/order" else UI_HTML
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):
        pass


class ApiHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            self.send_json(200, {"code": 0, "message": "success", "data": {"status": "ok"}})
        elif path == "/api/user/info":
            self.send_json(200, {"code": 0, "message": "success", "data": {"id": 1}})
        elif path == "/api/user/list":
            self.send_json(200, {"code": 0, "message": "success", "data": {"list": [{"id": 1}], "total": 1}})
        else:
            self.send_json(200, {"code": 0, "message": "success", "data": {}})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length:
            self.rfile.read(length)
        path = self.path.split("?", 1)[0]
        if path == "/api/login":
            self.send_json(200, {
                "code": 0,
                "message": "success",
                "data": {"token": "token_mock_prod", "expire_at": 4102444800},
            })
        elif path == "/api/user/create":
            self.send_json(200, {"code": 0, "message": "success", "data": {"id": 1001}})
        else:
            self.send_json(200, {"code": 0, "message": "success", "data": {}})

    def log_message(self, format, *args):
        pass


def serve_ui(port, cert, key):
    server = ThreadingHTTPServer(("0.0.0.0", port), UiHandler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()


def serve_api(port):
    ThreadingHTTPServer(("0.0.0.0", port), ApiHandler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ui-port", type=int, default=8443)
    parser.add_argument("--api-port", type=int, default=8081)
    parser.add_argument("--ui-cert", required=True)
    parser.add_argument("--ui-key", required=True)
    args = parser.parse_args()

    threading.Thread(target=serve_ui, args=(args.ui_port, args.ui_cert, args.ui_key), daemon=True).start()
    serve_api(args.api_port)
