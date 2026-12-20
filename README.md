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
  On Windows the app uses Segoe UI (Black) and Comic Sans MS instead (`hamster/fonts.py`).
- On Windows the menu bar icon is a tray icon next to the clock, and **Launch at login** (installed app only)
  writes the value `imjustagirl` under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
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
Live at https://mikolaj-mus.github.io/imjustagirl/, published by `.github/workflows/pages.yml`
on every push to `master` that changes `website/` (one-time setup: repo Settings → Pages → Source: GitHub Actions).
The download buttons link to the newest GitHub release:
`https://github.com/mikolaj-mus/imjustagirl/releases/latest/download/imjustagirl-macos.dmg` and `.../imjustagirl-windows-setup.exe`.

## Releasing
1. Bump `__version__` in `hamster/__init__.py`, commit and push.
2. `git tag v1.0.0 && git push origin v1.0.0` (the same version).
3. `.github/workflows/release.yml` builds the Mac installer on a GitHub Mac and the Windows installer on a GitHub
   Windows machine, then creates the release with both files. Follow it in the repo's Actions tab.

Neither installer is signed (that costs money), so each system warns the first time:
- macOS: open the app once, then System Settings → Privacy & Security → **Open Anyway**.
- Windows: "Windows protected your PC" → **More info** → **Run anyway**.

## Building the installers yourself
macOS (Apple Silicon, macOS 12 and later):
```
.venv/bin/pip install -r requirements-build.txt   # PyInstaller and Pillow, once
tools/build_macos.sh
```
This draws the icons (`tools/make_icon.py`), packages `dist/imjustagirl.app` with PyInstaller
(`imjustagirl.spec`) and wraps it in `dist/imjustagirl-macos.dmg` (drag the app to Applications).
With an Apple Developer ID, run `IDENTITY="Developer ID Application: ..." tools/build_macos.sh`, then notarize
the DMG with `xcrun notarytool submit dist/imjustagirl-macos.dmg --keychain-profile ... --wait`
and `xcrun stapler staple dist/imjustagirl-macos.dmg`.

Windows 10/11 (64-bit), with Python and [Inno Setup 6](https://jrsoftware.org/isdl.php) installed:
```
pip install -r requirements.txt -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File tools\build_windows.ps1
```
This makes `dist\imjustagirl-windows-setup.exe` (`installer/imjustagirl.iss`). It installs for the current
user without an admin prompt, adds a Start menu shortcut, and its uninstaller also removes launch at login
and the saved settings.
