# TLS and trust without a CA

## What's wrong today

Everything goes over plain TCP. Anyone on the same Wi-Fi running Wireshark can:
- **Read** every file you send (passive eavesdropper)
- **Modify** it in flight, or impersonate either side (active man-in-the-middle, e.g. via
  ARP spoofing, which takes about two commands with common tools)

Anyone on the LAN can also connect to your port and offer files. The accept dialog (PAS-302)
is your only defence there, and the name in it ("Alice's Laptop") is whatever the attacker
typed.

## What TLS gives you

TLS (the S in HTTPS) provides:
1. **Confidentiality:** bytes are encrypted
2. **Integrity:** tampering is detected
3. **Authentication:** you're talking to the holder of a specific private key

Points 1 and 2 work out of the box. Point 3 is the hard one: *which* key should you expect?

On the web, the answer is **certificate authorities**. Your browser trusts about 150 CAs, and
a CA signed a certificate saying "this key belongs to example.com". On a LAN between two
laptops there's no CA and no domain name, so that model doesn't fit.

## The alternatives

### Trust on first use (TOFU)
What SSH does. The first time you connect to a host, you see its key fingerprint, accept it,
and it's remembered. If the key ever changes: **big warning, refuse to connect**. This is
weak on the very first connection (an attacker present at that moment wins) and strong
afterwards.

### Out-of-band verification (pairing codes)
Make the first connection safe too: both screens show a short code derived from **both**
certificates' fingerprints, and the users check visually that the codes match. A
man-in-the-middle has to present *their own* certificate to each side, so the two sides
would compute different codes. That's why the code must cover both fingerprints. If it
covered only one, the attacker could forward the real certificate to one side.

Signal's "safety numbers" and Bluetooth's "confirm this 6-digit code" work this way.

### PAKE (password-authenticated key exchange)
Magic Wormhole's approach: both users type the same short code ("7-crossover-clockwork"),
and the protocol derives a strong key from it without an offline guessing attack being
possible. Very elegant, and more complex to implement. Worth reading about even if you
don't build it.

## In practice with Python's `ssl`

- Generate a self-signed cert + key once per device (the `cryptography` package).
- **Server:** `ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)`, `load_cert_chain(cert, key)`.
  Optionally request a client certificate (`verify_mode = CERT_OPTIONAL`/`CERT_REQUIRED`) so
  the server can identify the client too. That's *mutual TLS*.
- **Client:** `ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)`. Since the cert is self-signed,
  normal verification will fail. Disable hostname checking and CA verification, **then
  verify the peer's certificate fingerprint yourself** right after connecting
  (`writer.get_extra_info("ssl_object").getpeercert(binary_form=True)` → `sha256`).
  Turning verification off *without* replacing it with your own check gives you encryption
  that any man-in-the-middle can strip. That's a very common mistake.
- Pass the context to `asyncio.start_server(..., ssl=ctx)` and
  `asyncio.open_connection(..., ssl=ctx)`. The rest of your stream code doesn't change.

## Things that are easy to get wrong

- Private key file readable by other users → set `0o600` permissions.
- Logging certificate *private* data, or full fingerprints at INFO level all over the place.
- Comparing fingerprints with `==` is fine here (both are public). For comparing secrets,
  use `hmac.compare_digest`.
- Treating `device_name` as identity. Names are display text; the **fingerprint** is the
  identity.

## Read more

- Python docs: `ssl` → *Security considerations*
- `cryptography` docs: *X.509 tutorial*
- Magic Wormhole docs: *"How it works"*
- *Serious Cryptography* (Aumasson), chapters on TLS and key exchange, if you want depth
