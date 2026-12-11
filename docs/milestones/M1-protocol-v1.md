# M1 — Protocol v1

> **Goal:** Control messages stop being empty strings. They carry structured, validated,
> versioned metadata, so the two sides can agree on *who* they are and *what* is being sent.

Read [Designing a wire protocol](../learning/03-protocol-design.md) before starting.

---

## [ ] PAS-101 · spike · S — Write the protocol spec

**Background**
Right now the protocol lives only in code. Before adding fields, write down what the wire
format *is*, so you design it on purpose instead of letting it grow by accident.

**Task**
Create `docs/protocol.md`. It should describe:
- Byte layout of the control and chunk headers (endianness, sizes)
- Every message type: who sends it, when, and what the payload contains (JSON fields, types,
  required vs optional)
- A sequence diagram of: handshake → offer → accept → chunks → complete
- What happens on errors (unknown type, bad JSON, oversized payload)
- How the version number works (see PAS-103)

**Acceptance criteria**
- Someone could write a compatible client in another language using only this document.
- Keep it updated as the M1 and M2 tickets land.

---

## [ ] PAS-102 · feature · M — Typed JSON payloads for control messages

**Background**
`ControlMessage.payload` is a `str`. Every caller would have to `json.loads` it and poke at
dicts, which spreads parsing and validation around the codebase. Instead, the protocol layer
should turn bytes into **typed objects** and back.

**Task**
- Define a dataclass per control message payload, e.g. `Hello`, `FileOffer`, `FileAccept`, …
  (exact fields come from your spec).
- Add a way to go `dataclass → bytes` and `bytes → dataclass` for each message type.
- Validation lives here: missing field, wrong type, or unknown message type → one specific
  exception (e.g. `ProtocolError`), never a raw `KeyError` or `JSONDecodeError`.
- `send_control` / `receive_message` should work with these objects.

**Acceptance criteria**
- Round-trip tests for every message type.
- Tests for: invalid JSON, a missing required field, a field with the wrong type, and extra
  unknown fields. Decide whether those are ignored or rejected, and write down why in the spec.
- No code outside `protocol/` calls `json.loads`.

**Read first**
- `dataclasses.asdict`, `dataclasses.fields`
- Optional: compare with `pydantic` or `msgspec`. Write two lines in the spec on why you
  did or didn't use one. Doing it by hand is the better learning exercise.

<details><summary>Hints</summary>

- A registry `dict[MessageType, type]` mapping each message type to its payload class keeps
  encode/decode generic.
- `@dataclass(frozen=True)` makes messages immutable. That's nice for things that came off
  the wire.
- Messages that need no payload (e.g. `HELLO_ACCEPT`) can still be an empty dataclass. That
  keeps everything uniform.
</details>

---

## [ ] PAS-103 · feature · S — Protocol versioning in the handshake

**Background**
The day you change the protocol, an old and a new version of the app will try to talk.
They need to find out right away, not crash in the middle of a transfer.

**Task**
- `HELLO` carries `protocol_version`, `device_name`, and a stable `device_id` (a UUID
  generated once per install. For now, generating it at startup is fine. M7 persists it).
- The receiver rejects incompatible versions with `HELLO_REJECT` plus a `reason` field.
- `HELLO_ACCEPT` carries the receiver's own name and id, so **both** sides know who they're
  talking to.
- `PeerSession` exposes `peer_name` and `peer_id` after a successful handshake.

**Acceptance criteria**
- Test: same versions → READY, with peer info filled in on both sides.
- Test: different major versions → `RejectedHandshake` whose message includes the reason.

---

## [ ] PAS-104 · feature · S — `FILE_OFFER` schema

**Task**
Define what an offer carries. At minimum: a `transfer_id` (UUID), `file_name`, `size`
(bytes), `chunk_size`, and `sha256`. Think about: MIME type? Modification time? Multiple
files in one offer (probably not yet; note it for later)?

`FILE_ACCEPT` / `FILE_REJECT` reference the `transfer_id`. `FILE_REJECT` has a `reason`.
`FILE_COMPLETE` carries the `transfer_id`.

**Acceptance criteria**
- The schema is in `docs/protocol.md` with an example JSON for each message.
- Round-trip tests exist (they come from PAS-102's machinery).

**Question to answer in the spec:** the sender computes `sha256` *before* sending, so it has
to read the whole file twice. Is that acceptable? What's the alternative? (Hint: the hash
could go in `FILE_COMPLETE` instead.) Pick one and justify it.

---

## [ ] PAS-105 · chore · S — Reconsider `MAX_CHUNK_PAYLOAD_SIZE`

**Background**
It's 10 MB today. `readexactly(10MB)` keeps 10 MB in memory per transfer, and a malicious
peer can make you allocate it just by sending a header.

**Task**
Pick a chunk size and a max chunk size, and justify both in the spec. Typical values are
64 KB–1 MB. Measure if you want: transfer a 1 GB file over loopback with 16 KB, 256 KB, and
4 MB chunks once M2 works, and write the numbers down.
