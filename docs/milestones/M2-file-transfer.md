# M2 — File transfer core

> **Goal:** Two processes on the same machine can transfer a file of any size correctly,
> with **no UI involved**. Everything here is testable with `unittest` over loopback.

Read [Moving files safely](../learning/04-file-transfer.md) before starting.

---

## [ ] PAS-201 · feature · M — `FileSender`

**Background**
`transfer/sender.py` is empty. The sender owns one outgoing transfer: offer, wait for an
answer, stream chunks, signal completion.

**Task**
Implement a `FileSender` that, given a READY `PeerSession` and a `Path`:
1. Builds and sends a `FILE_OFFER`
2. Waits for `FILE_ACCEPT` or `FILE_REJECT` (with a timeout. A human has to click accept,
   so make it generous and configurable)
3. Streams the file in chunks, **never loading the whole file into memory**
4. Sends `FILE_COMPLETE`
5. Reports progress somehow (a callback is simplest: `on_progress(sent_bytes, total_bytes)`)

**Acceptance criteria**
- Sending a 0-byte file works.
- Sending a file whose size is an exact multiple of `chunk_size` works (an off-by-one
  classic).
- A rejected offer raises or returns a clear result, and no chunks are sent.
- Memory stays flat when sending a large file. Check it once manually with a 2 GB file and
  `htop`, or with `tracemalloc` in a test using a smaller file.

**Read first**
- `open(path, "rb")` + `f.read(n)` in a loop. Then look at `asyncio.to_thread`. File reads
  block, so should they happen on the event loop?

<details><summary>Hints</summary>

- Keep `FileSender` free of Qt. It should only know about `PeerSession` and a progress
  callback. The UI wraps it later (M3).
- Hashing (if you put it in the offer) is another full read. `hashlib.file_digest` exists
  since 3.11.
</details>

---

## [ ] PAS-202 · feature · M — `FileReceiver`

**Task**
Implement a `FileReceiver` that, given a READY session and a received `FileOffer`:
1. Decides whether to accept. For now, a callable `decide(offer) -> bool` that the caller
   passes in. The UI dialog plugs in here later.
2. Writes incoming chunks to a **temporary file in the destination folder**
3. Checks: chunk numbers are sequential, total bytes == `offer.size`, and the SHA-256
   matches
4. Only after all checks pass, atomically renames the temp file to its final name
5. On any failure, deletes the temp file

**Acceptance criteria**
- The received file is byte-identical to the source (compare hashes in the test).
- Corrupting one byte in a chunk (in a test, send a bad chunk on purpose) → transfer fails
  and **no file appears** at the destination.
- A peer sending more bytes than offered → transfer aborted.
- If a file with the same name already exists → don't overwrite it. Pick a rule
  (`photo (1).jpg`?) and test it.

---

## [ ] PAS-203 · bug (preventive) · S — Path traversal in received file names

**Background**
`file_name` comes **from the network**. A malicious sender can offer
`../../.bashrc` or `/etc/passwd`. If the receiver does
`download_dir / offer.file_name`, it writes wherever the attacker wants. This is one of the
most common real-world vulnerabilities in file-transfer tools.

**Task**
Sanitize the file name before using it. The receiver must only ever write directly inside
its download folder.

**Acceptance criteria**
Tests for at least: `../evil`, `/abs/path`, `sub/dir/file.txt`, `..`, `''`, a name with a
NUL byte, a Windows-style `..\\evil`, and a very long name (> 255 bytes). Each one is either
rejected or turned into a safe name, and the final resolved path is checked to be inside
the download dir.

**Read first**
- OWASP: *Path Traversal*
- `pathlib.PurePath.name`, `Path.resolve()`, `Path.is_relative_to()`

---

## [ ] PAS-204 · feature · M — Message dispatch in the server

**Background**
`PeerServer._handle_ready_session` currently `break`s after the first message. Now it needs
to actually route messages: a `FILE_OFFER` starts a `FileReceiver`, an unexpected message
type is a protocol error, and so on.

**Task**
- Implement the receive loop for a READY session.
- Think about who owns reading from the socket. Only **one** coroutine may call
  `readexactly` on a stream at a time. If `FileReceiver` reads chunks while the dispatch
  loop also reads, they'll steal each other's bytes. Choose a design and write down why in
  `docs/research/architecture.md`.

**Acceptance criteria**
- End-to-end test: start a `PeerServer` on port 0 (the OS picks a free one), connect a
  `PeerSession`, handshake, send a file with `FileSender`, and assert the file shows up in a
  `tempfile.TemporaryDirectory()`.
- Two files sent one after another over the same session both arrive.

<details><summary>Hints</summary>

Two common designs:
1. **Sequential:** the loop reads an offer, then hands control to the receiver, which reads
   until `FILE_COMPLETE`, then control returns to the loop. Simple. Only one transfer per
   session at a time.
2. **Demultiplexer:** one reader task reads *every* message and routes it to the right
   transfer by `transfer_id` (through an `asyncio.Queue` per transfer). Allows parallel
   transfers, but chunks would then need a `transfer_id` too.

Start with 1. You can revisit it in M5.
</details>

---

## [ ] PAS-205 · feature · S — CLI for testing without the GUI

**Task**
Add `python -m pyairsend.cli receive --port 9000 --dir ./inbox` and
`python -m pyairsend.cli send 127.0.0.1:9000 ./file.zip`. The receive side auto-accepts.

**Why:** you'll debug the protocol far faster without clicking through a GUI. And it's what
you'll use to test against a second machine (laptop ↔ desktop) before the UI is done.

**Acceptance criteria**
- Transfer a file between two real machines on your home network. Write the speed you got
  (MB/s) in `docs/research/benchmarks.md`.
