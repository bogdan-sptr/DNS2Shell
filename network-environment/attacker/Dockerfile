FROM python:3.13-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        tcpdump nmap iproute2 net-tools iptables dnsutils iputils-ping curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir scapy dnslib cryptography

WORKDIR /opt/mitm
CMD ["sleep", "infinity"]