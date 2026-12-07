#!/usr/bin/env python3
"""
Minimal HTTP + HTTPS site serving a fake login page over both
Omits Strict-Transport-Security header to enable SSL-strip vuln
logs submitted creds so successful attacks are visible
"""
import ssl, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

PAGE = b"""
<!doctype html>
<title>site.lab</title>
<h1>site.lab</h1>
<p>Join the secret lab chatroom by logging in first: <a href="https://site.lab/login">also possible to log in over HTTPS</a></p>
<form method="POST" action="/login">
    user:<input name="user"> pass:<input name="password" type="password"><button>login</button>
</form>
"""

class Handler(BaseHTTPRequestHandler):
    def _send(self, body):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        # We dont send a Strict-Transport-Security header
        # SSL stripping is not prevented
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self): 
        self._send(PAGE)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        creds = parse_qs(self.rfile.read(n).decode(errors="replace"))
        # scheme derived from whether the socket has TLS enabled
        scheme = "HTTPS" if isinstance(self.connection, ssl.SSLSocket) else "HTTP"
        # if over HTTP then downgrade worked
        print(f"[web] CREDENTIALS over {scheme}: {creds}", flush=True)
        self._send(b"<p>logged in</p>")

    def log_message(self, *a):
        pass

def serve(port, ctx=None):
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    if ctx: srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    print(f"[web] serving :{port} ({'https' if ctx else 'http'})", flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("/app/cert.pem", "/app/key.pem")
    threading.Thread(target=serve, args=(443, ctx), daemon=True).start() # HTTPS on a separate thread
    serve(80) # HTTP on main thread