# M7 — Ship it

> **Goal:** Someone who isn't you can install it, and it remembers their preferences.

---

## [ ] PAS-701 · feature · M — Settings page and persistence

**Task**
Fill in `SettingsPage`: device name, download folder, listening port, receive policy
(PAS-604), and theme. Persist with `QSettings`, or a TOML/JSON file in the right per-OS
location. Persist `device_id` here too (PAS-103 generated it fresh on every start).

**Read first**
- Qt docs: `QSettings`, `QStandardPaths`
- The `platformdirs` package: where config, data, and cache files belong on Linux/macOS/Windows,
  and why `~/.pyairsend` is impolite on Linux (XDG Base Directory spec)

**Acceptance criteria**
- Changing the port restarts the server on the new port without restarting the app.
- Settings survive a restart.

---

## [ ] PAS-702 · chore · M — CI

**Task**
A GitHub Actions workflow that runs ruff and the test suite on Linux, macOS, and Windows, on
each push and PR. Use `astral-sh/setup-uv`.

**Expect:** at least one test will fail on Windows (paths, sockets, or event loop
differences). Fix it. That's the point of this ticket.

---

## [ ] PAS-703 · feature · L — Packaging

**Task**
Produce something a friend can double-click. Options: PyInstaller, Nuitka, or Briefcase.
Try one and write down why you picked it. Start with your own OS.

**Acceptance criteria**
- A fresh VM or friend's computer without Python runs the app and completes a transfer.
- The firewall prompt on first run (Windows/macOS) is handled or at least documented.

---

## [ ] PAS-704 · chore · S — Release 0.1.0

**Task**
Write a `CHANGELOG.md` (keepachangelog format), tag `v0.1.0`, and have CI attach the built
artifacts to a GitHub Release. Update the README with screenshots.
