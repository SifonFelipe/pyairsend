# Designing a wire protocol

You're already doing this. These are the decisions worth making on purpose.

## 1. Binary vs text, and why mixing them is fine

- **Headers:** binary (`struct`). Fixed size, fast, easy to read with `readexactly`.
- **Control payloads:** JSON. Human-readable in logs, easy to extend, and speed is irrelevant
  for a few hundred bytes.
- **File data:** raw bytes. Never base64 it into JSON, which adds 33% for no reason.

That's the split PyAirSend already has. Many real protocols do the same: HTTP/2 uses binary
frames carrying headers and data, and WebSocket uses binary frames carrying text or binary.

## 2. Parse at the edge, use types inside

Bytes from the network should become a well-typed object **at one boundary**, and get
validated there. Past that point, the rest of the code trusts the object. The alternative,
dicts passed around with `msg["file_name"]` scattered everywhere, means validation is
everywhere, so in practice it's nowhere.

Search "parse, don't validate" for the classic essay on this idea.

## 3. Versioning

Rules that save you later:
- **Exchange versions first**, in the handshake, before anything else.
- **Major.minor:** a different major version → refuse. A different minor version → talk
  using the features both sides support.
- **Unknown JSON fields → ignore them** (be liberal in what you accept). This lets a newer
  peer add optional fields without breaking older ones. Unknown *message types* are another
  matter: a peer shouldn't send a type it doesn't know the other side supports, which is
  what the version handshake is for.
- **Never reuse a number.** If you remove `FILE_REJECT = 102`, leave a gap. Don't give 102 to
  something new.

## 4. Every request has an answer, and every answer has a timeout

Draw each exchange as a sequence diagram and ask, at every arrow, "what if this never
arrives?" Then: "what if it arrives twice?" and "what if the wrong message arrives here?"
Each of those needs a defined behaviour. That set of questions is most of protocol design.

## 5. State machines

A session is in exactly one state at a time, and each message is only valid in certain
states. `FILE_CHUNK` before `FILE_ACCEPT` is a protocol violation. Writing the states and
transitions as a table catches bugs before you write any code:

| State          | Message received  | Action                          | Next state      |
|----------------|-------------------|---------------------------------|-----------------|
| READY          | FILE_OFFER        | ask user                        | OFFER_PENDING   |
| OFFER_PENDING  | FILE_CHUNK        | protocol error → close          | DISCONNECTED    |
| …              | …                 | …                               | …               |

## 6. Identifiers

Use a `transfer_id` (UUID4) for every transfer, even if you only ever run one at a time per
session. It costs nothing, makes logs readable, and is required later for cancellation,
resume, and parallel transfers.

## Real protocols worth skimming

- **Magic Wormhole.** Python, peer-to-peer file transfer with PAKE-based pairing. Very close
  to this project. Read its docs on the protocol design.
- **LocalSend.** An open-source cross-platform AirDrop alternative. Its protocol is
  documented on GitHub (it's HTTP-based, an interesting contrast).
- **RFC 6455 (WebSocket), section 5.2.** A compact, well-explained binary framing format.
