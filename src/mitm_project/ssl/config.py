# SSL stripping settings (lab only)

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = 8080

UPSTREAM_HOST = "10.10.10.5"
UPSTREAM_PORT = 443

SITE_HOSTS = ["site.lab", "web", "web.lab", "10.10.10.5"]
ALLOWED_HOSTS = {"site.lab", "web", "web.lab", "10.10.10.5"}

VERIFY_CERT = False

TIMEOUT = 10