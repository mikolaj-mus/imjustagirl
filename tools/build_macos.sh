#!/bin/bash
# Build dist/imjustagirl.app and the installer dist/imjustagirl-macos.dmg.
# Run from anywhere:  tools/build_macos.sh
# Needs: .venv (or $PYTHON) with requirements.txt and requirements-build.txt installed.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-.venv/bin/python}"   # CI sets PYTHON
# "-" signs ad-hoc (no Apple Developer account). With one, set e.g.
# IDENTITY="Developer ID Application: Your Name (TEAMID)" and notarize the DMG afterwards.
IDENTITY="${IDENTITY:--}"
DMG=dist/imjustagirl-macos.dmg

# PyInstaller calls lipo/codesign. The standalone Command Line Tools work even
# when the Xcode license hasn't been accepted, so prefer them when present.
CLT=/Library/Developer/CommandLineTools
if [ -z "${DEVELOPER_DIR:-}" ] && [ -x "$CLT/usr/bin/lipo" ]; then export DEVELOPER_DIR="$CLT"; fi

echo "==> icon"
"$PY" tools/make_icon.py

echo "==> app"
"$PY" -m PyInstaller --clean --noconfirm imjustagirl.spec

echo "==> sign ($IDENTITY)"
if [ "$IDENTITY" = "-" ]; then
  codesign --force --deep --sign - dist/imjustagirl.app
else
  codesign --force --deep --options runtime --timestamp --sign "$IDENTITY" dist/imjustagirl.app
fi
codesign --verify --deep --strict dist/imjustagirl.app

echo "==> dmg"
rm -rf dist/dmg "$DMG"
mkdir -p dist/dmg
cp -R dist/imjustagirl.app dist/dmg/
ln -s /Applications dist/dmg/Applications
for try in 1 2 3; do   # hdiutil now and then fails with "Resource busy" on CI machines
  hdiutil create -volname imjustagirl -srcfolder dist/dmg -fs HFS+ -format UDZO -ov "$DMG" >/dev/null && break
  [ "$try" = 3 ] && exit 1
  sleep 5
done
rm -rf dist/dmg
if [ "$IDENTITY" != "-" ]; then codesign --sign "$IDENTITY" --timestamp "$DMG"; fi

echo "Done: $DMG ($(du -h "$DMG" | cut -f1))"
