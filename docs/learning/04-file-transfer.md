# Moving files safely

Copying bytes from A to B is easy. Doing it so that **the receiver never ends up with a
corrupt, partial, or misplaced file** takes more thought.

## Streaming, not slurping

`data = path.read_bytes()` on a 4 GB video means 4 GB of RAM. Read in chunks instead:

```
open → loop { read chunk_size → send → await drain } → close
```

Memory use is then about one chunk, whatever the file size. On the receiving side it's the
same idea: write each chunk as it arrives.

Disk I/O is blocking. With a 256 KB chunk on an SSD it's usually fast enough to do inline,
but on a slow USB drive or network share it can stall the event loop. `asyncio.to_thread`
is the escape hatch. Measure before you decide.

## Integrity: did I get the right bytes?

TCP has a checksum, but it's a weak 16-bit one, and it doesn't protect against bugs in
*your* code (an off-by-one in chunking, a dropped chunk, a write to the wrong offset).
Compute a **SHA-256** of the file on both ends and compare.

- `hashlib.sha256()` supports incremental `update(chunk)`, so the receiver hashes as it
  writes, at no extra cost.
- The sender either hashes before sending (an extra full read, but the hash can go in the
  offer) or while sending (the hash goes in `FILE_COMPLETE`). Both are valid. Pick one in
  PAS-104.

## Atomicity: never leave a half-file

If the transfer dies at 60%, the user must **not** find a `video.mp4` that's 60% of a video.

The standard technique:
1. Write to a temp file **in the same directory** as the destination, e.g.
   `.video.mp4.pyairsend-part`
2. When everything is received and the hash matches → `os.replace(tmp, final)`
3. On any error → delete the temp file (in a `finally` or `except`)

Why the same directory? `os.replace` is atomic only *within one filesystem*. `/tmp` is often
a different filesystem (tmpfs), and then the "rename" turns into a slow copy that can fail
halfway.

For extra durability, `f.flush(); os.fsync(f.fileno())` before the rename makes sure the
data is physically on disk, so a power cut right after won't leave an empty file.

## Never trust names from the network

The sender controls `file_name`. Assume it's hostile:

- `../../.config/autostart/evil.desktop` → path traversal
- `/etc/cron.d/x` → absolute path. `Path("downloads") / "/etc/x"` gives `/etc/x`, because
  pathlib discards the left side when the right side is absolute!
- `CON`, `NUL`, `aux.txt` → reserved names on Windows
- 4,000 characters → exceeds the filesystem limit (usually 255 bytes)
- Names with `\x00`, newlines, or Unicode right-to-left override characters (`‮`) that
  make `exe.txt` display as `txt.exe`

Defence: take only the final component, strip or replace bad characters, reject empty names
and `.`/`..`, truncate, then **resolve the full path and check it's still inside the
download dir**. That last check is the one that actually guarantees safety. The rest just
makes the names nicer.

## Name collisions

`photo.jpg` already exists. Options: overwrite (bad default), refuse, or rename to
`photo (1).jpg`. Watch out for the race: checking `exists()` and then creating is a TOCTOU
bug. `open(path, "xb")` (exclusive create) fails atomically if the file exists.

## Read more

- Python docs: `os.replace`, `hashlib.file_digest`, `tempfile`
- Dan Luu, *Files are hard* (an essay on how surprisingly difficult safe file writes are)
- OWASP, *Path Traversal*
