# PyAirSend — Milestones

This folder works like a small issue tracker. Each milestone is a file. Each ticket inside it
is written the way a lead would hand it to you at work: some context, what to do, how
"done" is judged, and where to read more. **None of them include the solution.**

## How to work a ticket

1. Read the whole ticket, including **Background** and **Read first**.
2. Make a branch: `git switch -c m1/PAS-104-file-offer-schema`.
3. Write or update tests **before you call it done**. Every ticket has acceptance criteria.
   Each one should map to a test or to a manual check you can describe.
4. Open the **Hints** only after you've been stuck for a while. They're hidden on purpose.
5. Tick the box in the milestone file and merge. Write a commit message that a reviewer
   could understand without the ticket in front of them.

## Definition of done (applies to every ticket)

- [ ] `uv run -m unittest discover -s tests -v` passes
- [ ] No new `print()` calls in library code (after PAS-001 lands)
- [ ] New public functions/classes have a one-line docstring
- [ ] You could explain *why* you chose your approach in two sentences

## Ticket types

| Type    | Meaning                                                              |
|---------|----------------------------------------------------------------------|
| feature | New behaviour                                                        |
| bug     | Something that's wrong today. Reproduce it first, ideally in a test. |
| chore   | Tooling or cleanup, no behaviour change                              |
| spike   | Research only. The output is a short note in `docs/research/`, not code. |

Sizes: **S** ≈ an evening, **M** ≈ a few evenings, **L** ≈ a weekend or more.

## Milestones

| #  | Milestone                                              | Goal                                               |
|----|--------------------------------------------------------|----------------------------------------------------|
| M0 | [Foundations](M0-foundations.md)                       | Fix the cracks before building on top              |
| M1 | [Protocol v1](M1-protocol-v1.md)                       | Messages carry structured, versioned metadata      |
| M2 | [File transfer core](M2-file-transfer.md)              | Send one file correctly between two processes (no UI) |
| M3 | [Wire it to the UI](M3-ui-integration.md)              | A human can send and accept a file from the app    |
| M4 | [Discovery](M4-discovery.md)                           | No more typing IP addresses                        |
| M5 | [Robustness](M5-robustness.md)                         | Survive real networks and real users               |
| M6 | [Security](M6-security.md)                             | Encrypted, and you know who you're talking to      |
| M7 | [Ship it](M7-ship-it.md)                               | Settings, packaging, CI                            |
| ★  | [Stretch goals](stretch.md)                            | Pick whatever sounds fun                           |

Do them in order. M4 and M6 can swap places, but M2 has to come before M3.

## Learning notes

Short explainers live in [`../learning/`](../learning/). Tickets link to them where they apply.

- [TCP is a stream, not messages](../learning/01-tcp-framing.md)
- [asyncio + Qt in one process](../learning/02-asyncio-and-qt.md)
- [Designing a wire protocol](../learning/03-protocol-design.md)
- [Moving files safely](../learning/04-file-transfer.md)
- [Finding devices on a LAN](../learning/05-discovery.md)
- [TLS and trust without a CA](../learning/06-security.md)
