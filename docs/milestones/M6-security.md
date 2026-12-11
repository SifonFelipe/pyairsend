# M6 — Security

> **Goal:** Nobody on the same café Wi-Fi can read your files in transit, and you can tell
> whether "Alice's Laptop" is *really* Alice's laptop.

Read [TLS and trust without a CA](../learning/06-security.md) before starting.

---

## [ ] PAS-601 · spike · S — Threat model

**Task**
Write `docs/research/threat-model.md`. List the attackers: someone passively sniffing the
Wi-Fi, an active man-in-the-middle, a malicious peer on the LAN, a malicious peer you *did*
accept. For each one: what can they do today, what do you want to prevent, and which ticket
prevents it. Be honest about what you **won't** defend against.

---

## [ ] PAS-602 · feature · M — TLS on every connection

**Task**
- On first run, generate a self-signed certificate and private key per device. Store them
  in the app data dir, with the key file readable only by the user (`chmod 600`).
- Both `start_server` and `open_connection` use `ssl=` contexts.
- Since there's no CA, normal certificate verification can't work. Decide what you verify
  instead (→ PAS-603).

**Acceptance criteria**
- Wireshark on the loopback interface during a transfer shows a TLS handshake and then
  unreadable application data. Take a screenshot and put it in the research doc.

**Read first**
- Python docs: `ssl` module → *SSL contexts*, *Certificates*
- `cryptography` package docs: *X.509 → Tutorial → Creating a self-signed certificate*

---

## [ ] PAS-603 · feature · M — Pairing and trust on first use (TOFU)

**Task**
- The first time two devices connect, both show a short code derived from the **pair of
  certificate fingerprints** (e.g. 6 digits). The users check that the codes match and click
  "Pair".
- After pairing, store the peer's fingerprint alongside its `device_id` (saved devices from
  PAS-404).
- Later connections: a known `device_id` with a **different** fingerprint is refused, with a
  loud warning (this is the "REMOTE HOST IDENTIFICATION HAS CHANGED" moment from SSH).

**Acceptance criteria**
- Tests: a first connection needs pairing, a second one doesn't, and a changed certificate
  is rejected.
- You can explain why the code must depend on *both* fingerprints.

---

## [ ] PAS-604 · feature · S — Receive policy

**Task**
Settings: "Accept files from: Nobody / Paired devices only / Everyone (ask each time)".
Paired devices can optionally get "auto-accept". Also add a max incoming file size and a
check for free disk space before accepting (`shutil.disk_usage`).
