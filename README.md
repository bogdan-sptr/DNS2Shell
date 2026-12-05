# DNS2Shell's Automated MITM Toolkit

**Lab on Offensive Security Project**

Designing and implementing an automated man-in-the-middle tool that combines and has the capability to chain
three classic LAN attacks. These include : **ARP cache poisoning**, **DNS cache poisoning** and **SSL stripping** into a single
automated workflow which can be deployed inside any local network. Where other previous tools, such as Ettercap, leave the
attacker to wire these different stages together, we aim to implement a seamless and straightforward tool that an 
attacker can use to take over communication inside any network they have access to.

## The tool

The entire implementation lives inside `src/mitm_project/`, which is mounted on the `attacker` host inside the isolated network environment.

## The Network Environment

The development and testing of the tool are all performed in an isolated network environemnt composed of 5 hosts (attacker, victim,
recursive DNS resolver, authoritative DNS server and a HTTP/HTTPS web server that the victim interacts with). The environment has been built
such that all three attacks can be demonstrated within the same session, as expected in a real scenario.

More information regarding the network environment can be found [here](docs/network-env.md), such as the network topology, commonly used commands, as well as 
the design rationale.