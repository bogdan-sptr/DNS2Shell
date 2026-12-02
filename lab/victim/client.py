#!/usr/bin/env python3
"""
Naive client, which resolves the target via the IP address and the LAB resolver 
later on so DNS poisoning is visible end-to-end (#! TODO: update this once DNS is implemented
). Simply browses over HTTPS + HTTP and submits fake creds on the webserver.
Made to have as much traffic so the attacker can always sniff strip or poison something.
"""

import argparse, socket, ssl, time, urllib.request, urllib.parse, re
from urllib.parse import urlparse
from dnslib import DNSRecord, QTYPE

def resolve(host, resolver):
    try: # if IP skip DNS 
        socket.inet_aton(host); return host
    except OSError:
        pass
    # UDP over port 53 query to lab resolver
    q = DNSRecord.question(host)
    ans = DNSRecord.parse(q.send(resolver, 53, timeout=3))
    for rr in ans.rr:
        if rr.rtype == QTYPE.A:
            return str(rr.rdata)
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
                # land on the site using HTTP
                landing = urllib.request.Request(f"http://{ip}/", headers={"Host": host})
                page = urllib.request.urlopen(landing, timeout=5).read().decode(errors="replace")
                print(f"[victim] GET http://{host}/ (resolved {ip}) ok", flush=True)

                # we follow the link as served so MitM rewriting submits the credentials in cleartext
                m = re.search(r'href="(https?://[^"]*?)/login"', page)
                login_scheme = "https" if (m and m.group(1).startswith("https")) else "http"
                body = urllib.parse.urlencode({"user": "bob", "password": "S3CreT_PassW0rD"}).encode()
                req2 = urllib.request.Request(f"{login_scheme}://{ip}/login", data=body, headers={"Host": host})
                ctx = nov if login_scheme == "https" else None
                print(f"[victim] POST {login_scheme}://{host}/login -> {urllib.request.urlopen(req2, timeout=5, context=ctx).status}", flush=True)


        except Exception as e:
            print(f"[victim] error: {e}", flush=True)
        time.sleep(a.interval)

if __name__ == "__main__":
    main()
