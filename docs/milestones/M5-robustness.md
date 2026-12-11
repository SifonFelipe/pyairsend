# M5 — Robustness

> **Goal:** The happy path works. Now make every *unhappy* path end in a clear state and a
> clear message, never a hang, a half-written file, or a traceback.

---

## [ ] PAS-501 · feature · M — Cancel a transfer from either side

**Task**
- Add a `TRANSFER_CANCEL` message (`transfer_id`, `reason`). Update the spec.
- A Cancel button on the transfer row. Either side can cancel at any time: during the offer,
  mid-stream, or right before complete.
- The receiver deletes its temp file. Both sides end up in the "cancelled" state.

**Acceptance criteria**
Tests for cancelling: by the sender before acceptance, by the sender mid-stream, by the
receiver mid-stream. After each one, the session is still usable for the next transfer
(unless you decide cancelling closes the session. Then document that).

**Read first**
- asyncio docs: *Task cancellation*. `CancelledError` must almost never be swallowed. Learn
  why, and learn what `try/finally` guarantees during cancellation.

---

## [ ] PAS-502 · bug · M — Peer vanishes mid-transfer

**Background**
Pull the network cable (or turn off Wi-Fi) on the sender halfway through a transfer. TCP
won't tell the receiver anything: no FIN or RST arrives, so `readexactly` can wait
**forever**.

**Task**
- Add a per-read idle timeout during transfers ("no bytes for 15 s → abort")
- Add an application-level heartbeat (`PING`/`PONG`) for idle sessions, so the Devices page
  learns about dead peers (this closes the gap left in PAS-305)
- Read about TCP keepalive (`SO_KEEPALIVE`) and write two lines on why the default
  settings (about 2 hours on Linux) aren't enough here

**Acceptance criteria**
- Turning off Wi-Fi on one machine mid-transfer → the other side shows "failed: peer
  unreachable" within about 20 s, and no temp file is left behind.

---

## [ ] PAS-503 · feature · L — Resume interrupted transfers

**Background**
A 4 GB transfer that dies at 95% shouldn't restart from zero.

**Task**
Design it first, in the spec: what does the receiver keep (a partial file plus metadata)?
How does the sender learn where to continue (`FILE_ACCEPT` could carry `resume_from`)? How
do you know the partial file is from the *same* source file (hash, size, mtime?)? When do
partials expire?

Then implement it.

**Acceptance criteria**
- Kill the sender at about 50%, restart, send the same file again → the transfer continues
  from about 50%, and the final file hash matches.

---

## [ ] PAS-504 · chore · M — Integration test harness

**Task**
Build a test helper that spins up two full peers (server + controller, no windows) in one
event loop. Then write scenario tests: handshake rejected, offer declined, 10 files in a
row, a 100 MB file, cancel, and peer disconnect.

Also consider a "chaos" stream wrapper that delays, splits, or drops bytes to simulate a bad
network.

**Acceptance criteria**
- The full suite runs in under 30 s.
- The suite has caught at least one bug you didn't know about. (It will.)

---

## [ ] PAS-505 · feature · S — Fuzz the decoder

**Background**
Anything that parses bytes from the network should survive *random* bytes. It's allowed to
reject them, but never crash in an unexpected way or allocate gigabytes.

**Task**
Use `hypothesis` to throw random byte strings and random valid-looking headers at
`receive_message` and the payload decoders. The only allowed outcomes: a valid message, or
your `ProtocolError` / `IncompleteReadError`.

**Read first**
- Hypothesis docs: *Quick start*, `@given`, `st.binary()`
