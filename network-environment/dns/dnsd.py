#!/usr/bin/env python3
"""
Dual-role DNS server, both for the authoritative and recursive implementation.
Can widen the blind race window using the --answer-delay argument in the Dockerfile.
Every query / miss / cache insert is logged so the cache is observable.
Serves on both UDP and TCP/53 through a single select loop, so TCP and UDP share one cache and reply logic.
"""
import argparse, random, socket, time, select
from dnslib import DNSRecord, RR, QTYPE, A, RCODE

TTL = 30
CACHE = {} # (name, qtype) -> (ip, expiry_epoch)

def log(*a):
    print("[dns] ", *a, flush=True)

def parse_map(items):
    m = {}
    for it in (items or []):
        name, ip = it.split("=", 1)
        m[name.rstrip(".").lower()] = ip
    return m

def listen_both_TCP_and_UDP():
    """
    Get the response for every DNS request on either UDP/53 or TCP/53,
    where respond(reply_bytes) sends the answer back over whichever transport it first arrived on,
    adding the 2 byte prefix DNS-over-TCP requires.
    """
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("0.0.0.0", 53))
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp.bind(("0.0.0.0", 53))
    tcp.listen(16)
    while True:
        # watch both and handle whichever is ready on one thread
        # CACHE is touched sequentially so no locks
        ready, _, _ = select.select([udp, tcp], [], [])
        for sock in ready:
            if sock is udp:
                data, peer = udp.recvfrom(4096)
                yield data, lambda reply, peer=peer: udp.sendto(reply, peer)
            else:
                conn, _ = tcp.accept()
                # for half-open connections
                conn.settimeout(3)
                try:
                    hdr = conn.recv(2) # the 2 byte prefix
                    if len(hdr) < 2:
                        conn.close()
                        continue
                    n = int.from_bytes(hdr, 'big')
                    body = b""
                    while len(body) < n:
                        chunk = conn.recv(n - len(body))
                        if not chunk:
                            break
                        body += chunk
                except OSError:
                    conn.close()
                    continue
                # client hung up
                if len(body) < n:
                    conn.close()
                    continue

                def respond(reply, conn=conn):
                    conn.sendall(len(reply).to_bytes(2, "big") + reply)
                    conn.close()
                
                yield body, respond

def serve_auth(zone, args):
    # accept traffic on all interfaces for port 53, using the requested scheme 
    log(f"authoritative {list(zone)} with answer-delay={args.answer_delay} ms (UDP&TCP)")
    for data, respond in listen_both_TCP_and_UDP():
        req = DNSRecord.parse(data)
        name = str(req.q.qname).rstrip(".").lower()
        reply = req.reply()
        reply.header.aa = 1
        if req.q.qtype == QTYPE.A and name in zone:
            reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(zone[name]), ttl=TTL))
        else:
            reply.header.rcode = RCODE.NXDOMAIN
        if args.answer_delay:
            time.sleep(args.answer_delay / 1000.0)
        respond(reply.pack())

def ask_upstream(qname, upstream_ip, args):
    # in case we want to remove this entropy add --fixed-txid in the compose
    # --fixed-txid reduces the difficulty of spoofing the DNS cache
    txid = 0x1337 if args.fixed_txid else random.getrandbits(16)
    q = DNSRecord.question(qname)
    q.header.id = txid
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if args.fixed_sport:
        s.bind(("0.0.0.0", args.fixed_sport))
    elif args.sport_range:
        lo, hi = map(int, args.sport_range.split("-"))
        s.bind(("0.0.0.0", random.randint(lo, hi)))
    s.settimeout(3)
    s.sendto(q.pack(), (upstream_ip, 53))
    log(f"MISS {qname}: ask {upstream_ip} txid={txid} sport={s.getsockname()[1]}")
    deadline = time.time() + 3
    try:
        while time.time() < deadline:
            try:
                data, src = s.recvfrom(4096)
            except socket.timeout:
                break
            reply  = DNSRecord.parse(data)
            if reply.header.id != txid: # reject wrong TXID guess
                continue
            ips = [str(rr.rdata) for rr in reply.rr if rr.rtype == QTYPE.A]
            if ips:
                log(f"ACCEPT {qname} -> {ips[0]} (txid matched, src={src[0]})")
                return ips[0]
    finally:
        s.close()
    return None

def serve_recursive(upstreams, args):
    log(f"recursive {upstreams} fixed_txid={args.fixed_txid} fixed_sport={args.fixed_sport} (UDP&TCP)")
    # we apply the same reply logic for both modes of transportation
    for data, respond in listen_both_TCP_and_UDP():
        req = DNSRecord.parse(data)
        name = str(req.q.qname).rstrip(".").lower()
        key = (name, req.q.qtype)
        now = time.time()
        hit = CACHE.get(key)
        if hit and hit[1] > now:
            ip, ttl_left = hit[0], int(hit[1] - now)
            log(f"HIT {name} -> {ip}")
        else:
            # query upstream, once every TTL (30s)
            zone = next((z for z in upstreams if name == z or name.endswith("." + z)), None)
            if not zone:
                r = req.reply()
                r.header.rcode = RCODE.NXDOMAIN
                respond(r.pack())
                continue
            ip = ask_upstream(name, upstreams[zone], args)
            if ip is None:
                r = req.reply()
                r.header.rcode = RCODE.SERVFAIL
                respond(r.pack())
                continue
            CACHE[key] = (ip, now + TTL)
            ttl_left = TTL
            log(f"CACHE INSERT {name} -> {ip}")
        reply = req.reply()
        reply.add_answer(RR(req.q.qname, QTYPE.A, rdata=A(ip), ttl=ttl_left))
        respond(reply.pack())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zone", nargs="*")
    ap.add_argument("--upstream", nargs="*")
    ap.add_argument("--fixed-txid", action="store_true")
    ap.add_argument("--fixed-sport", type=int, default=0)
    ap.add_argument("--sport-range") # random source port in a small range
    ap.add_argument("--answer-delay", type=int, default=0)
    args = ap.parse_args()
    if args.zone: 
        serve_auth(parse_map(args.zone), args)
    elif args.upstream:
        serve_recursive(parse_map(args.upstream), args)
    else:
        ap.error("must have --zone (for auth) or --upstream (for recursive)")

if __name__ == "__main__":
    main()
