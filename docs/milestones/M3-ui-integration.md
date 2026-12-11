# M3 — Wire it to the UI

> **Goal:** A non-technical person can open the app on two computers, pick a device,
> choose a file, and the other person sees an accept dialog and a progress bar.

Read [asyncio + Qt in one process](../learning/02-asyncio-and-qt.md) before starting.

---

## [ ] PAS-301 · feature · M — `TransferController`

**Background**
`app/controllers/transfer_controller.py` is empty. Right now `DevicesPage` owns the
sessions, and the server is owned by `MainWindow`. Pages shouldn't own networking state: the
Send page needs the sessions too, and the Transfers page needs to see every transfer.

**Task**
Create a `QObject`-based controller that:
- Owns the `PeerServer` and the outgoing sessions (move them out of `DevicesPage` /
  `MainWindow`)
- Exposes **signals** the pages connect to, e.g. `peer_connected`, `peer_disconnected`,
  `incoming_offer`, `transfer_progress`, `transfer_finished`, `transfer_failed`
- Exposes **async methods** the pages call, e.g. `connect_to(ip, port)`,
  `send_file(peer_id, path)`, `answer_offer(transfer_id, accept)`

**Acceptance criteria**
- No page imports anything from `pyairsend.connection` or `pyairsend.transfer` directly.
- The controller can be instantiated and unit-tested without a `QApplication` window, or at
  least without showing one.

**Read first**
- Qt docs: *Signals & Slots*
- Search "Model–View–Controller Qt" or "humble object pattern" to see why logic gets pulled
  out of widgets

---

## [ ] PAS-302 · feature · M — Accept/reject dialog for incoming files

**Background**
`server.py` has `accepted = True  # TODO`, and `FileReceiver` takes a `decide` callable.
The interesting part: the network code is *awaiting* a decision, and the decision comes from
a human clicking a button at some later time.

**Task**
- Incoming offers show a dialog: "**Alice's Laptop** wants to send you `holiday.zip`
  (412 MB). Accept / Decline".
- The receiving coroutine waits for the answer without blocking the UI.
- If nobody answers within N seconds, auto-decline and close the dialog.

**Acceptance criteria**
- The UI stays responsive while the dialog is open (you can still switch pages).
- Two offers arriving at once both get handled correctly (two dialogs, or a queue).

<details><summary>Hints</summary>

An `asyncio.Future` is a box that someone else fills in later. The network side creates
one, emits a signal carrying the offer, and `await`s the future. The dialog's button
handler calls `future.set_result(True/False)`. Watch out: what if the future was already
cancelled (timeout) when the user clicks?
</details>

---

## [ ] PAS-303 · feature · S — Send page: pick a device and files

**Task**
- A device list (connected peers, showing `peer_name`, not IP)
- A "Choose files…" button (`QFileDialog.getOpenFileNames`)
- A "Send" button, enabled only when a device and at least one file are selected
- Bonus: drag and drop files onto the page (`dragEnterEvent` / `dropEvent`)

**Acceptance criteria**
- Sending several files sends them one after another (or in parallel, if you went with the
  demultiplexer in PAS-204).

---

## [ ] PAS-304 · feature · M — Transfers page with progress

**Background**
`widgets/transfer_row.py` is empty. The Transfers page should list every transfer, both
incoming and outgoing.

**Task**
- One row per transfer: direction, file name, peer, a `QProgressBar`, speed (MB/s), and
  status (waiting / transferring / done / failed / declined)
- Finished incoming transfers get an "Open folder" button
  (`QDesktopServices.openUrl(QUrl.fromLocalFile(...))`)

**Acceptance criteria**
- The progress bar updates smoothly during a 1 GB transfer, **and the UI doesn't stutter**.
  If you emit a signal for every 64 KB chunk, that's ~16,000 signals per GB. Throttle the
  updates (e.g. at most 10 per second) and explain your approach in the PR.

---

## [ ] PAS-305 · feature · S — Devices page shows real connection state

**Background**
`widgets/device_row.py` is empty, and `DevicesPage` only shows a status label. Also: if the
peer quits, nothing on our side notices until we try to send.

**Task**
- List connected devices with name, address, and a state indicator
- Detect disconnects. Who notices first, and how? (A reader loop gets
  `IncompleteReadError`. See PAS-204.)
- A "Disconnect" button per device

**Acceptance criteria**
- Close the app on machine B → within a few seconds machine A shows B as disconnected.
  If it can't notice that fast, say why and link to the M5 ticket that fixes it.

---

## [ ] PAS-306 · chore · S — Home page that's actually useful

The Home page is a bare `<h1>`. Show this device's name, its IP addresses on the LAN (the
ones a peer should type, not `0.0.0.0`), the listening port, and the server status.

**Read first**
- Why `socket.gethostbyname(socket.gethostname())` often returns `127.0.1.1` on Linux, and
  the "connect a UDP socket to 8.8.8.8 and read `getsockname()`" trick (no packet is sent)
