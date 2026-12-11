# asyncio + Qt in one process

## Two event loops that each want to own the thread

A GUI app is an **event loop**: wait for an event (click, repaint, timer), handle it, repeat.
If a handler takes 3 seconds, nothing repaints for 3 seconds and the window shows as
"Not responding".

asyncio is *also* an event loop: wait for a socket to become readable or a timer to fire,
resume the coroutine that was waiting on it, repeat.

Both want to be "the loop" running on the main thread. There are three ways to resolve that:

1. **Threads.** Qt on the main thread, asyncio (or blocking sockets) on a worker thread.
   They talk via signals or queues. Works, but every shared object now needs locking.
2. **One loop that serves both.** **qasync** does this. It implements asyncio's event loop
   *on top of* Qt's, so a coroutine and a button click are dispatched by the same loop, on
   the same thread. No locks needed. This is what PyAirSend uses.
3. Drop one of them. For example, use Qt's own `QTcpSocket` instead of asyncio.

## What qasync gives you

- `QEventLoop(app)` + `asyncio.set_event_loop(loop)`: from then on, `asyncio.ensure_future`
  schedules onto Qt's loop.
- `@asyncSlot()`: lets a Qt signal (like `clicked`) start a coroutine. Without it, connecting
  `clicked` to an `async def` just creates a coroutine object that never runs.

## Rules that keep you out of trouble

1. **Never block.** `time.sleep`, `socket.recv` (blocking), `requests.get`, and big
   `file.read()` calls freeze the UI *and* stall every network transfer, because it's all
   one thread. For blocking work, use `await asyncio.to_thread(fn, ...)`.
2. **Keep references to tasks.** `asyncio.ensure_future(...)` returns a Task. If nothing
   holds a reference, it can be garbage-collected mid-flight. (`app.py` already stores
   `self._server_task`. Good.)
3. **Exceptions in tasks are silent** until the task is garbage-collected ("Task exception
   was never retrieved"). Either await the task somewhere, or attach a
   `task.add_done_callback(...)` that logs failures.
4. **Signals are your API between layers.** The network layer shouldn't touch widgets. It
   emits `transfer_progress(id, sent, total)`, and the page decides how to show it. This also
   makes the network layer testable without a window.
5. **Don't flood the UI.** Every signal → slot → repaint costs something. Emitting 16,000
   progress updates per GB will make the UI choppy. Throttle (PAS-304).

## A pattern you'll need: waiting for a human

The network coroutine needs a yes/no answer that comes from a dialog at some unknown later
time. The tool for that is a **Future**:

```
network side:  fut = loop.create_future(); emit(incoming_offer, offer, fut); accept = await fut
UI side:       on Accept click → if not fut.done(): fut.set_result(True)
```

The `fut.done()` check matters: the network side may have timed out and cancelled it
already (PAS-302).

## Why closeEvent is tricky

Qt's `closeEvent` is a plain synchronous function, but cleanup (closing sockets) is async.
Today's code ignores the first close, runs `_shutdown()` as a task, then closes again. That's
a reasonable pattern. Understand it before you change it (PAS-003).

## Read more

- pythonguis.com: *PySide6 Signals, Slots & Events* (already in `docs/research/pyside6.md`)
- qasync README and examples on GitHub
- Python docs: *Developing with asyncio* (debug mode, `PYTHONASYNCIODEBUG=1`, which reports
  slow callbacks that block the loop)
