# Starting up the network
Make sure that you have **Docker Desktop** installed, you can find it [here](https://www.docker.com/products/docker-desktop/). 
Start by opening up a separate terminal and moving into `DNS2Shell/lab`. Then:

```bash
docker compose up --build -d # build images + start in background
docker compose ps # list containers and their status
docker compose logs -f victim web # follow specific logs (victim and web in this case) Ctrl+C to stop following
docker compose restart victim # restart one container
docker compose down # stop + remove everything
```
## 1. Seeing & talking between containers

```bash
# discovery
docker compose exec attacker nmap -sn 10.10.10.0/24            # who's alive
docker compose exec attacker nmap -sV -p80,443 10.10.10.5      # what web runs
docker compose exec attacker nmap -sU -p53 10.10.10.4          # DNS (once enabled)

# connectivity / services
docker compose exec attacker ping -c3 10.10.10.5
docker compose exec attacker curl -s -i http://10.10.10.5/     # hit web over HTTP
docker compose exec attacker curl -skI https://10.10.10.5/     # HTTPS headers (self-signed -> -k)
docker compose exec attacker dig @10.10.10.4 site.lab +short   # ask the resolver (once enabled)

# look at Layer 2 / sniff (MUST be inside a container; the host can't see this net)
docker compose exec victim ip neigh                            # a host's ARP cache
docker compose exec attacker tcpdump -i eth0 -n                # live capture
docker compose exec attacker tcpdump -i eth0 -nA 'tcp port 80' # with payloads (see cleartext creds)

# resource use
docker compose stats
```

## 2. Confirm it's working

```bash
docker compose logs --tail=15 victim    # GET http -> 200, POST /login -> 200
docker compose logs --tail=15 web       # [web] CREDENTIALS over HTTP: {...}
docker compose exec attacker ping -c2 10.10.10.5
docker compose exec attacker nmap -sn 10.10.10.0/24    # sees .2 .3 .5
```
## 3. Working with the containers

Do everything from *inside* a container (the attacker has all the tools). They can be expanded on by adding to its specific docker file:

```bash
docker compose exec attacker bash          # shell on the attacker (use `sh` on the others)
# then, inside:
#   nmap -sn 10.10.10.0/24
#   curl -s -i http://10.10.10.5/
#   tcpdump -i eth0 -nA 'tcp port 80'
#   exit        (leaves the container running)
```