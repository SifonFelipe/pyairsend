# Finding devices on a LAN

## The problem

Device B listens on `192.168.1.37:12345`. Device A has no idea that address exists.
Discovery means: **B announces itself, A listens for announcements**, with no central server.

## Unicast, broadcast, multicast

- **Unicast:** to one IP. You need to know the address already, which is the problem.
- **Broadcast:** to `255.255.255.255` (or the subnet broadcast, e.g. `192.168.1.255`).
  Every host on the subnet receives it, whether it cares or not. IPv4 only, and never crosses
  routers.
- **Multicast:** to a group address like `224.0.0.251`. Only hosts that *joined* the group
  get it (via IGMP). Works with IPv6 too. Usually stays within the local subnet.

All of these use **UDP**. TCP needs a single known peer, so it can't broadcast.

## Option A: your own beacon

Every few seconds, send a small UDP datagram to a multicast group:
`{"app":"pyairsend","id":"…","name":"…","port":12345}`. Every instance listens on that group
and keeps a table of `id → (address, last_seen)`. Entries expire after about 3 missed
beacons.

It's a good learning exercise: you'll touch `socket.setsockopt`, `IP_ADD_MEMBERSHIP`, and
`SO_REUSEADDR`. But you'll also reinvent caching, conflict handling, and multi-interface
handling.

## Option B: mDNS + DNS-SD (Zeroconf)

This is the standard. It's what Apple Bonjour, Linux Avahi, printers, Chromecasts, and
AirDrop's Wi-Fi side use.

- **mDNS** (RFC 6762): DNS queries and answers sent over multicast `224.0.0.251:5353`, for
  names ending in `.local`.
- **DNS-SD** (RFC 6763): a naming convention on top of DNS for describing *services*:
  - `PTR _pyairsend._tcp.local.` → lists the instances, e.g. `Felipe's PC._pyairsend._tcp.local.`
  - `SRV` for an instance → hostname + port
  - `TXT` for an instance → small key=value metadata (your `device_id`, version, …)
  - `A`/`AAAA` → the IP addresses

The Python `zeroconf` package implements both. You *register* a `ServiceInfo` to advertise,
and run a `ServiceBrowser` to receive add/remove/update callbacks. Use its asyncio API
(`AsyncZeroconf`) so it doesn't block the Qt loop.

Bonus: OS tools can already see your service, which makes debugging much easier:
`avahi-browse -art` (Linux), `dns-sd -B _services._dns-sd._udp` (macOS).

## Real-world complications

- **Firewalls.** UDP 5353 inbound and your TCP port both need to be allowed. On first run,
  Windows shows a firewall prompt.
- **AP/client isolation.** Many public, guest, or corporate Wi-Fi networks block
  device-to-device traffic entirely. Discovery fails and so does the TCP connection. The
  manual IP fallback and a clear error message matter here.
- **Multiple interfaces.** Ethernet + Wi-Fi + Docker bridges + VPN means the same device can
  show up with several IPs. Deduplicate by `device_id`, not by IP.
- **Seeing yourself.** You receive your own announcements. Filter them out.
- **Goodbyes are best-effort.** A clean shutdown sends a "goodbye" (TTL=0). A crash or
  pulled plug doesn't, so the entry lingers until its TTL expires.

## Where Bluetooth fits

Your `docs/research/bluetooth.md` concluded that Bluetooth is too slow for data but fine for
discovery. That's roughly AirDrop's design: BLE advertisements to find nearby devices, then a
direct Wi-Fi link for the bytes. BLE discovery (`bleak`) works without being on the same
network, but it's much harder to make work across platforms. Good stretch goal, bad first
implementation.

## Read more

- RFC 6763 sections 4–7. It's more readable than most RFCs.
- `python-zeroconf` README and `examples/` folder
- Beej's Guide, the section on broadcast packets
