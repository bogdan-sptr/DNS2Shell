# Network Environment

The isolated environment, defined with Docker Compose, is a small network comprised of a victim that's constantly interacting with a web server, which serves both
HTTPS and HTTP, and two DNS servers, a recursive version that the victim queries and the authoritative counterpart behind it, which allows us to actually poison the cache and verify it afterwards. 
It is set as internal to contain the attacks and keep traffic clean on the real network the host is connected to. Every host inside the simulated environment has a designated fixed address so targets 
can not change between runs. The five hosts are constructed to be the minimum necessary to chain all three proposed attacks end to end. We built it as such to be able to demonstrate them all in a single 
build, without a need for reconfiguration between runs.

## Current running services

| Host | IP | What it is | What you can do to or with it |
| --- | --- | --- | --- | 
| `attacker` | `10.10.10.2` | The host we test the tool from, with basic offensive tools (nmap, tcpdump, scapy), IP forwarding enabled so the victim stays online, as well as the ability to craft raw packets. | Launching all three automated attacks. |
| `victim` | `10.10.10.3` | A naive client host that repeats every 5s: resolves `site.lab` via the DNS resolver, fetches the webpage over HTTP, submits some credentials on the login link it is served. | Primary target of the attack. Main goals are to poison its ARP cache, feed it a forged DNS answer or strip the HTTPS login to recover the sent credentials. |
| `dns` | `10.10.10.4` | The recursive resolver the victim trusts on the network. It caches the answers with a TTL of 30s and its implementation is deliberately weakened, having a fixed source port, with only the TXID providing entropy | The DNS cache-poisoning main target, for which a forged answer accepted here is served to the victim, available throughout the entire cache lifetime. |
| `web` | `10.10.10.5` | The actual web server serving `site.lab`. It serves the same login form on HTTP and HTTPS (self-signed), whilst omitting the HSTS header, which is the usual defense against SSL-stripping. Logs each submitted input along with the scheme used. | SSL-stripping main target and the legitimate destination that recursive DNS should point towards. |
| `auth-dns` | `10.10.10.6` | Authoritative DNS server for `site.lab`. It answers with a delay of 1.5s to simulate a real world scenario and allow the attack enough of a window for the DNS poisoning to be possible. | Upstream resolver the recursive DNS queries when missing its cache. |

## Starting up the network
Make sure that you have **Docker Desktop** installed, you can find it [here](https://www.docker.com/products/docker-desktop/). 
Start by opening up a separate terminal and moving into `DNS2Shell/network-environment`. Then:

```bash
docker compose up --build -d # build images + start in background
docker compose ps # list containers and their status
docker compose logs -f victim web # follow specific logs (victim and web in this case)
docker compose restart victim # restart one container
docker compose down # stop + remove everything
```

### Interacting with the network

The fastest way to start working is to get a shell in the attacker box. The following command will drop you into one:
```bash
docker compose exec attacker bash
exit # to leave whenever
```
Some discovery and service checks you can run are as follows:

```bash
nmap -sn 10.10.10.0/24 # should have .2-.6 (live hosts)
nmap -sV -p80,443 10.10.10.5 # web server should serve on both HTTP and HTTPS ports
dig @10.10.10.4 site.lab +short # check that the recursive DNS returns the correct IP for the web server
curl -s -i http://10.10.10.5/ # should return the login page over HTTP
curl -skI https://10.10.10.5/ # check for HTTPS headers
```
Commands can also be ran from outside the interactive shell, as follows:

```bash
docker compose exec attacker nmap -sn 10.10.10.0/24
docker compose exec attacker dig @10.10.10.4 site.lab +short
```

