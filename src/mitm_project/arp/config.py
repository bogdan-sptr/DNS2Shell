# the ports needed to discover role
 
PROBE_PORTS = {"web": [80, 443], "dns":[53]}

ENABLE_FORWARDING = "sysctl -w net.ipv4.ip_forward=1"

SCAN_TIMEOUT = 2
REPOISON_DELAY = 2