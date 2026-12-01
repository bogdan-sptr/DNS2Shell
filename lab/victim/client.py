#!/usr/bin/env python3
"""
Naive client, which resolves the target via the IP address and the LAB resolver 
later on so DNS poisoning is visible end-to-end (#! TODO: update this once DNS is implemented
). Simply browses over HTTPS + HTTP and submits fake creds on the webserver.
Made to have as much traffic so the attacker can always sniff strip or poison something.
"""

import argparse, socket, ssl, time, urllib.request, urllib.parse
from urllib.parse import urlparse
from dnslib import DNSRecord, QTYPE

def resolve(host, resolver):
    try: # if IP skip DNS 
        socket.inet_aton(host); return host
    except OSError:
        pass
    #! TODO implement DNS resolver
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resolver", default="10.10.10.4")
    ap.add_argument("--url", default="http://site.lab/")
    ap.add_argument("--interval", type=int, default=5)
    a = ap.parse_args()

    host = urlparse(a.url).hostname
    nov = ssl.create_default_context()
    nov.check_hostname = False
    nov.verify_mode = ssl.CERT_NONE

    while True:
        try:
            ip = resolve(host, a.resolver)
            print(f"[victim] {host} -> {ip}", flush=True)
            if ip:
                r = urllib.request.Request(f"http://{ip}/", headers={"Host": host})
                print(f"[victim] GET http://{host}/ -> {urllib.request.urlopen(r, timeout=5).status}", flush=True)
                body = urllib.parse.urlencode({"user": "bob", "password": "S3crEt_pAsswOrd"}).encode()
                r = urllib.request.Request(f"http://{ip}/login", data=body, headers={"Host": host})
                print(f"[victim] POST /login (cleartext) -> {urllib.request.urlopen(r, timeout=5).status}", flush=True)
                r = urllib.request.Request(f"https://{ip}/", headers={"Host": host})
                print(f"[victim] GET https://{host}/ -> {urllib.request.urlopen(r, timeout=5, context=nov).status}", flush=True)
                body = urllib.parse.urlencode({"user": "Bobo", "password": "S3crEt_pAsswOrd_Fin@L"}).encode()
                r = urllib.request.Request(f"http://{ip}/login", data=body, headers={"Host": host})
                print(f"[victim] POST /login (cleartext) -> {urllib.request.urlopen(r, timeout=5).status}", flush=True)
                r = urllib.request.Request(f"https://{ip}/", headers={"Host": host})
                print(f"[victim] GET https://{host}/ -> {urllib.request.urlopen(r, timeout=5, context=nov).status}", flush=True)
        except Exception as e:
            print(f"[victim] error: {e}", flush=True)
        time.sleep(a.interval)

if __name__ == "__main__":
    main()
