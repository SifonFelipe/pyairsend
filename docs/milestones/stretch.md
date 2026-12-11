# ★ Stretch goals

Unordered. Pick whatever sounds fun once M0–M3 are done.

- [ ] **Send text / clipboard.** A `TEXT` message type and a "Send clipboard" button
  (`QGuiApplication.clipboard()`). Small, and immediately useful.
- [ ] **Folders.** Send a directory tree. Do you tar it on the fly, or offer many files with
  relative paths? (Re-read PAS-203 first: relative paths from the network are dangerous.)
- [ ] **Parallel transfers** on one session (the demultiplexer design from PAS-204).
- [ ] **Bandwidth limit** setting (token bucket). A good exercise in async timing.
- [ ] **Compression** negotiated in the handshake (`zlib`/`zstd`), skipped for
  already-compressed types (zip, jpg, mp4).
- [ ] **System tray** icon with "Receive mode" and notifications (`QSystemTrayIcon`).
- [ ] **QR code pairing.** Show a QR code with IP, port, and fingerprint. A phone or webcam
  scans it.
- [ ] **Web receiver.** A tiny HTTP page (aiohttp) so a phone without the app can upload
  files to you.
- [ ] **Bluetooth LE discovery** (`bleak`): advertise over BLE, transfer over Wi-Fi. That's
  roughly how AirDrop works.
- [ ] **Benchmark write-up.** Throughput vs chunk size vs TLS on/off, plotted. Where's the
  bottleneck: disk, CPU, network, or Python?
