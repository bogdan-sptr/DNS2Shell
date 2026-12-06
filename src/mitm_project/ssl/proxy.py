import http.client
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from . import config
from .rewriter import clean_request_headers, clean_response_headers, rewrite_body


class StripHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        self.relay()

    def do_HEAD(self):
        self.relay()

    def do_POST(self):
        self.relay()

    def relay(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in config.ALLOWED_HOSTS:
            self.send_error(403, "host not in lab scope")
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else None

        url = urlsplit(self.path)
        path = url.path or "/"
        if url.query:
            path += "?" + url.query

        print(f"[*] {self.command} {host}{path}")
        if body:
            print(f"    body: {body[:200]}")

        headers = clean_request_headers(self.headers.items())
        headers.append(("Host", config.SITE_HOSTS[0]))

        ctx = ssl.create_default_context()
        if not config.VERIFY_CERT:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

        conn = http.client.HTTPSConnection(
            config.UPSTREAM_HOST, config.UPSTREAM_PORT,
            context=ctx, timeout=config.TIMEOUT,
        )
        try:
            conn.request(self.command, path, body=body, headers=dict(headers))
            resp = conn.getresponse()
            data = resp.read()
        except (OSError, http.client.HTTPException) as e:
            print(f"    [!] upstream error: {e}")
            self.send_error(502, f"upstream error: {e}")
            return
        finally:
            conn.close()

        data = rewrite_body(data, resp.getheader("Content-Type", ""))

        self.send_response(resp.status, resp.reason)
        for name, value in clean_response_headers(resp.getheaders()):
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

        print(f"    -> {resp.status} ({len(data)} bytes)")

    def log_message(self, fmt, *args):
        pass  


def run_proxy():
    server = ThreadingHTTPServer((config.LISTEN_HOST, config.LISTEN_PORT), StripHandler)
    print(f"[*] listening on :{config.LISTEN_PORT}, "
          f"upstream https://{config.UPSTREAM_HOST}:{config.UPSTREAM_PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] stopped")
        server.server_close()