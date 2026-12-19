# imjustagirl

A little hamster that lives on your desktop.
It walks along the bottom of the screen and on top of your windows, sits, eats seeds,
sleeps, and reacts to the mouse.

## Run from PyCharm
1. Open this `desktop-hamster` folder in PyCharm.
2. Settings → Project → Python Interpreter → Add → Existing → `desktop-hamster/.venv/bin/python`.
3. Right-click `main.py` → Run. Use the red Stop button to close it.

From a terminal: `.venv/bin/python main.py` (Ctrl+C to stop).
Fresh setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Launcher and menu bar
- Starting the app opens a small launcher. On the first run you give your hamster a name
  (saved in the app's preferences); after that the launcher greets it and has a **Start** button.
- A hamster icon in the menu bar has Show/Hide pet, **Launch at login**, **Speech bubbles**, Open/Hide launcher and Quit.
- Fonts are built into macOS: Arial Rounded MT Bold and Hiragino Maru Gothic in the launcher, Chalkboard SE in speech clouds.
- **Launch at login** (macOS) writes `~/Library/LaunchAgents/com.imjustagirl.app.plist`,
  which runs `main.py --autostart` with the same Python that started the app (use the `.venv` one).
  At login the hamster appears straight away, without the launcher. Turning the switch off deletes the file.
- Closing the launcher (red X or **Hide window**) only hides it; the app keeps running in the menu bar.
  To quit, use **Quit {name}** (e.g. "Quit Lusia") in the launcher, the menu bar or the right-click menu.

## Interactions
- Point the cursor at the hamster: it waves or gets happy (and wakes up if it's asleep).
- Its eyes follow the cursor; a fast cursor nearby scares it away.
- Drag it with the left mouse button and throw it; it falls with gravity.
- Click: it giggles. Double-click: it jumps.
- Right-click: menu (Feed, Sleep, Jump, Walk, Run, Take a bath, Hide, Quit). The hamster only bathes when you choose it here.
- It talks now and then in little thought clouds ("Squeak!", "I'm just a girl", ...).
  Turn this off or on with **Speech bubbles** in the launcher, the menu bar or the right-click menu.

## Website
`website/` is the static front page (HTML, CSS and a little JS, no build step).
Open `website/index.html` in a browser, or serve it with `python3 -m http.server -d website 8000`.
The walking hamster uses sprite sheets drawn with the app's own renderer; after changing the
hamster's look, run `.venv/bin/python tools/render_sprites.py` and paste the printed layout into `website/hamster.js`.
The download links point to placeholder files in `website/downloads/`.
