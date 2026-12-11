# M4 — Discovery

> **Goal:** Open the app on two machines on the same Wi-Fi and they see each other
> automatically. Typing IPs becomes the fallback.

Read [Finding devices on a LAN](../learning/05-discovery.md) before starting.

---

## [ ] PAS-401 · spike · S — mDNS/DNS-SD vs UDP broadcast

**Task**
Write `docs/research/discovery.md` comparing:
1. Rolling your own UDP broadcast/multicast beacon
2. mDNS + DNS-SD (Bonjour/Avahi), via the `zeroconf` package
3. Bluetooth LE advertising (you already noted Bluetooth is fine for discovery, just not for
   data)

For each one: how it works, what's hard, cross-platform support, firewall implications, and
battery or network cost. End with a decision.

**Questions to answer**
- What's the difference between broadcast and multicast?
- Why do many corporate or university networks block both? What does the app do then?
- What does `avahi-browse -a` show on your network right now?

---

## [ ] PAS-402 · feature · M — Advertise this device

**Task**
While the server is running, advertise a service (e.g. `_pyairsend._tcp.local.`) with:
the port, plus TXT records for `device_id`, `device_name`, and `protocol_version`.
Stop advertising on shutdown.

**Acceptance criteria**
- `avahi-browse -r _pyairsend._tcp` (Linux) or `dns-sd -B _pyairsend._tcp` (macOS) shows
  your device while the app runs, and stops showing it after you quit.
- The shutdown path from PAS-003 still finishes quickly.

**Read first**
- `python-zeroconf` README. Use the **asyncio** API (`AsyncZeroconf`,
  `AsyncServiceInfo`). The blocking API inside a qasync loop will freeze the UI.

---

## [ ] PAS-403 · feature · M — Browse and list nearby devices

**Task**
- Browse for the service type and keep a live list of discovered peers in the controller
  (new signal: `peer_discovered` / `peer_lost`)
- The Devices page shows a "Nearby" section. Click → connect + handshake.
- Filter out **yourself**. Your own advertisement shows up too, so compare `device_id`.

**Acceptance criteria**
- Start machine B after A → B appears on A without a refresh.
- Quit B → it disappears from A within a reasonable time (document what "reasonable" means
  for mDNS and why).
- A machine with two network interfaces (Ethernet + Wi-Fi) doesn't show up twice.

---

## [ ] PAS-404 · feature · S — Saved devices

**Task**
Remember devices you've connected to (`device_id` → name, last known address) and show them
under "Saved" even when they're offline. They come online when discovery sees them again,
**matched by `device_id`, not IP**. IPs change, especially on DHCP.

Storage can be a JSON file for now. M7 moves it to proper app settings.
