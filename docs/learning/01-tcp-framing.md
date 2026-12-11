# TCP is a stream, not messages

## The core idea

TCP gives you a **reliable, ordered stream of bytes**. That's all it gives you. It has no
notion of "a message". If the sender does

```python
writer.write(b"HELLO")
writer.write(b"WORLD")
```

the receiver might get `b"HELLOWORLD"` in one read, or `b"HEL"` then `b"LOWOR"` then `b"LD"`.
Any split is legal. Networks, kernel buffers, and Nagle's algorithm all merge and split data
however they like.

So every protocol on top of TCP has to answer one question: **where does one message end
and the next begin?** That's called *framing*.

## The three classic answers

| Strategy            | Example                         | Trade-off                                    |
|---------------------|---------------------------------|----------------------------------------------|
| Delimiter           | HTTP headers end with `\r\n\r\n`, line protocols use `\n` | Simple to read by eye. The payload can't contain the delimiter unless you escape it. |
| Fixed size          | Every message is 512 bytes      | Trivial to parse, wasteful                   |
| **Length prefix**   | `[type][length][payload]`       | Binary-safe, efficient. Most binary protocols use it. |

PyAirSend already uses length prefixes. Look at `CONTROL_HEADER = "!BI"`: 1 byte of type,
then a 4-byte unsigned length in network byte order (`!` = big-endian). Then
`reader.readexactly(n)` keeps reading until it has exactly `n` bytes, which hides the
splitting problem.

## Things that follow from this

- **`readexactly` raises `IncompleteReadError`** if the stream closes before `n` bytes
  arrive. That's how you detect "peer hung up in the middle of a message".
- **Never trust the length field.** It came from the network. If someone sends
  `length = 4_000_000_000`, a naive `readexactly(length)` tries to buffer 4 GB. That's why
  `assert_message_size` runs *before* reading the payload, and why
  `test_rejects_oversized_chunk_before_reading_its_payload` exists. Good instinct.
- **Silence isn't disconnection.** If the other machine loses power, no FIN or RST packet is
  ever sent. Your `readexactly` waits forever. Only timeouts or heartbeats detect this
  (PAS-502).
- **Only one reader per stream.** If two coroutines both call `readexactly` on the same
  `StreamReader`, they'll each get pieces of the other's messages. Exactly one place should
  own reading (PAS-204).
- **`write()` doesn't send.** It puts bytes in a buffer. `await drain()` waits until the
  buffer is small enough again. That's *backpressure*: without `drain()`, a fast sender
  piles the whole file into RAM.

## Try it

```bash
# terminal 1
nc -l 9000 | xxd
# terminal 2
python -c "import socket,struct;s=socket.create_connection(('127.0.0.1',9000));s.send(struct.pack('!BI',1,5)+b'hello')"
```

You'll see `01 00 00 00 05 68 65 6c 6c 6f`: your exact wire format.

## Read more

- Beej's Guide to Network Programming, sections 5–7 (C, but the concepts carry over exactly)
- Python docs: *asyncio Streams*
- "The TCP/IP Guide" chapter on TCP segments and Nagle, if you want depth
