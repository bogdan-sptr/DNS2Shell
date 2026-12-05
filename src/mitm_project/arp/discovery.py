import socket
import ipaddress
from scapy.all import ARP, Ether, srp, conf, get_if_list, get_if_addr
from scapy.utils import ltoa
from config import PROBE_PORTS, SCAN_TIMEOUT

def find_lab_iface():
    candidates = []
    for iface in get_if_list():
        ip = get_if_addr(iface)
        if ip and ip != "0.0.0.0" and not ip.startwith("127."):
            candidates.append(iface)
    if len(candidates) == 1: return candidates
    return conf.iface  # Use scapy's default


def get_subnet(iface):
    my_ip = get_if_addr(iface)
    for net, mask, gw, routed_iface, addr, metric in conf.route.routes:
        if routed_iface == iface and mask != 0:
            network = ltoa(net)
            netmask = ltoa(mask)
            cidr = ipaddress.ip_network(f"{network}/{netmask}", strict=False)
            return str(cidr), my_ip # returning the subnet and my own ip address
    return str(ipaddress.ip_network(my_ip + "/24", strict=False)), my_ip

def scan(subnet):
    pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=subnet)
    ans, _ =srp(pkt,timeout=SCAN_TIMEOUT, verbose=False)
    return [(r.psrc, r.hwsrc) for _, r in ans]


def _tcp_open(ip, port, timeout=1):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # make a TCP/IPv4 socket
    s.settimeout(timeout) # give up after 1s if no response
    try:
        s.connect((ip, port))
        return True
    except Exception: 
        return False
    finally:
        s.close() # release the socket no matter success or fail


def identify_roles(hosts, my_ip):
    roles = {}
    for ip, mac in hosts:
        if ip == my_ip:
            continue
        if any(_tcp_open(ip, port) for port in PROBE_PORTS["web"]):
            roles["web"] = (ip, mac)
        elif any(_tcp_open(ip, port) for port in PROBE_PORTS["dns"]):
            roles["dns"] = (ip, mac)
        else: 
            roles["victim"] = (ip, mac)
    return roles 


# Used for testing 
if __name__ == "__main__":
    iface = find_lab_iface()
    subnet, my_ip = get_subnet(iface)
    print(f"[*] interface={iface}   subnet={subnet}   me={my_ip}")

    hosts = scan(subnet)
    print(f"[*] live hosts: {hosts}")

    roles = identify_roles(hosts, my_ip)
    for role, (ip, mac) in roles.item():
        print(f"    {role:6} -> {ip} {mac}") # pad to at least 6 characters wide