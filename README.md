# Desktop Hamster (Chomik)

A desktop pet in the spirit of the old chomikuj.pl hamster and the Windows XP search dog.
It walks along the bottom of the screen and on top of your windows, sits, eats seeds,
sleeps, and reacts to the mouse.

## Run from PyCharm
1. Open this `desktop-hamster` folder in PyCharm.
2. Settings → Project → Python Interpreter → Add → Existing → `desktop-hamster/.venv/bin/python`.
3. Right-click `main.py` → Run. Use the red Stop button to close it.

From a terminal: `.venv/bin/python main.py` (Ctrl+C to stop).
Fresh setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Interactions
- Point the cursor at the hamster: it waves or gets happy (and wakes up if it's asleep).
- Its eyes follow the cursor; a fast cursor nearby scares it away.
- Drag it with the left mouse button and throw it; it falls with gravity.
- Click: it giggles. Double-click: it jumps.
- Right-click: menu (feed, sleep, jump, walk, quit).
