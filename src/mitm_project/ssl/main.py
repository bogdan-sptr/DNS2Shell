import argparse

from . import config
from .proxy import run_proxy


def parse_args():
    p = argparse.ArgumentParser(description="Lab-only SSL stripping proxy")
    p.add_argument("--upstream", default=config.UPSTREAM_HOST,
                   help="IP of the HTTPS server (the web container)")
    p.add_argument("--port", type=int, default=config.LISTEN_PORT,
                   help="port the victim connects to")
    return p.parse_args()


def main():
    args = parse_args()
    config.UPSTREAM_HOST = args.upstream
    config.LISTEN_PORT = args.port
    run_proxy()


if __name__ == "__main__":
    main()