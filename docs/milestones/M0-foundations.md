# M0 — Foundations

> **Goal:** Clean up the problems that would hurt later. Each ticket is small, which makes
> this a good warm-up. Several are real bugs in the current code.

---

## [ ] PAS-001 · chore · S — Replace `print` with `logging`

**Background**
`server.py` and `app.py` use `print()`. That's fine early on, but you can't filter it, add
timestamps to it, or turn it off. Once several connections run at once you won't be able to
tell which line came from which peer.

**Task**
- Every module that needs logs gets its own `logger = logging.getLogger(__name__)`.
- Configure logging once, in `run_app()` (or `main.py`). Never configure it in library modules.
- Pick sensible levels: connection opened/closed → INFO, every message received → DEBUG,
  unexpected errors → `logger.exception(...)`.
- Add a `--debug` CLI flag (`argparse`) that switches the level to DEBUG.

**Acceptance criteria**
- `grep -rn "print(" pyairsend/` returns nothing.
- Running with `--debug` shows per-message logs. Running without it doesn't.

**Read first**
- Python docs: *Logging HOWTO*, the "Basic" and "Advanced" tutorials
- Why `logging.getLogger(__name__)` and not the root logger

---

## [ ] PAS-002 · bug · S — Server crashes noisily when a client never says HELLO

**Background**
In `PeerServer._handle_connection`, `asyncio.wait_for(session.receive_handshake(), 5.0)` can
raise `TimeoutError`. The `except Exception as e: raise` block re-raises it, so it escapes
the connection callback. asyncio then logs a scary traceback ("Unhandled exception in
client_connected_cb"). A peer that connects and stays silent shouldn't produce a traceback
on the server. It's an expected case.

**Reproduce**
Run the app, then from another terminal: `nc 127.0.0.1 12345` and wait 5 seconds.

**Task**
- Decide which exceptions are *expected* (timeout, peer disconnected, garbage bytes,
  `InvalidMessageType`) and which are actual bugs.
- Expected ones get a single log line and a clean close. Unexpected ones get
  `logger.exception`.
- Remove the `except Exception as e: raise` block. It does nothing.

**Acceptance criteria**
- A test opens a raw connection to a `PeerServer`, sends nothing, and checks that the
  server closes the connection within about 5 seconds and no exception escapes.
  Hint: lower the timeout in the test by making it a constructor argument.
- A test that sends a non-HELLO message first gets disconnected cleanly.

**Read first**
- [TCP is a stream, not messages](../learning/01-tcp-framing.md)
- asyncio docs: `asyncio.start_server` → *client_connected_cb*

---

## [ ] PAS-003 · bug · S — Shutdown depends on a timeout hack

**Background**
`MainWindow._shutdown` wraps `server.stop()` in `wait_for(..., timeout=2.0)`. Since Python
3.12, `Server.wait_closed()` waits for **every open connection** to finish. Inbound sessions
sit in `receive_message()` forever, so the stop would hang without the timeout. The timeout
hides the real issue: the server doesn't track its own sessions.

**Task**
- Have `PeerServer` keep a collection of its live inbound sessions (added after the handshake,
  removed in `finally`).
- `stop()` closes the listening socket, *then* closes every tracked session, *then* awaits
  `wait_closed()`.
- `stop()` on a server that never started shouldn't raise `AttributeError` (it does today:
  `self.server` isn't set in `__init__`).

**Acceptance criteria**
- A test starts a server, connects a client, completes the handshake, calls `stop()`, and
  checks that it returns in well under a second.
- `PeerServer(...).stop()` without `start()` doesn't raise.
- You can remove `SHUTDOWN_TIMEOUT` from `app.py`, or keep it only as a safety net.

**Read first**
- Python 3.12 changelog entry for `asyncio.Server.wait_closed`
- [asyncio + Qt in one process](../learning/02-asyncio-and-qt.md)

---

## [ ] PAS-004 · bug · S — Encoder lets you send what the decoder will reject

**Background**
`Decoder` enforces `MAX_CONTROL_PAYLOAD_SIZE` and `MAX_CHUNK_PAYLOAD_SIZE`. `Encoder`
doesn't. A sender can happily build a 20 MB chunk. The receiver kills the connection, and
the sender gets a confusing error far from the cause.

**Task**
Make the encoder check the same limits and fail early, with a clear error.

**Acceptance criteria**
- `test_codec.py` has tests for oversized control and oversized chunk on the **encode** side.
- The limit check lives in one place, not copy-pasted.

---

## [ ] PAS-005 · chore · S — Dev tooling

**Task**
- Add a `[dependency-groups] dev = [...]` section with `ruff` (and optionally `pytest`).
  You can keep `unittest` as the test style. pytest runs it fine.
- Add a `[tool.ruff]` config and fix what it reports.
- Update the README with how to run the app, the tests, and the linter.
- Delete `TODO.md`. Its single item is covered by M1.

**Acceptance criteria**
- `uv run ruff check .` is clean.
- Someone cloning the repo can run the app from the README alone.

**Read first**
- uv docs: *Managing dependencies → Development dependencies*
- Ruff docs: *Configuring Ruff*, rule sets `E`, `F`, `I`, `B`, `UP`

---

## [ ] PAS-006 · spike · S — Read your own code like a reviewer

**Task**
Write `docs/research/architecture.md` (one page at most). Cover:
- A diagram (ASCII is fine) of the layers: `transport` → `protocol` → `connection` →
  `transfer` → `app`. Which layer may import which?
- The connection state machine (`ConnectionStatus`) as a drawn graph. List every transition
  and the method that causes it. Are any transitions missing or weird? (Look at what
  happens to `current_status` after `reject_handshake`. The server closes the socket right
  after, but the status says `CONNECTED`.)
- Three things you'd change, and why.

**Why this ticket exists:** at work, people expect you to understand code before you change
it. This is that step, written down.
