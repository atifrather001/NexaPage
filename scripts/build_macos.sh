#!/usr/bin/env bash
# Run on the user's Mac Studio, using native Apple Silicon Python (not Rosetta).
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo "Run this on an Apple Silicon Mac using a native terminal."; exit 1; }
PYTHON="${PYTHON:-python3}"
"$PYTHON" -c 'import platform,sys; assert platform.machine()=="arm64", "Use an arm64 Python"; assert (3,10)<=sys.version_info[:2]<=(3,14), "Use Python 3.10–3.14 (3.12 recommended)"'
"$PYTHON" -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm --clean --onedir --windowed --name NexaPage \
  --icon nexapage/assets/icon.icns --add-data "nexapage/assets:nexapage/assets" \
  --osx-bundle-identifier com.nexasecureai.nexapage --target-arch arm64 main.py
dist/NexaPage.app/Contents/MacOS/NexaPage --smoke-test
VERSION="$(python -c 'from nexapage import __version__; print(__version__)')"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
ditto dist/NexaPage.app "$STAGE/NexaPage.app"
ln -s /Applications "$STAGE/Applications"
cp nexapage/assets/THIRD_PARTY_NOTICES.txt "$STAGE/"
cp LICENSE "$STAGE/LICENSE.txt"
hdiutil create -overwrite -volname "NexaPage" -srcfolder "$STAGE" -format UDZO "dist/NexaPage-${VERSION}-macOS-arm64.dmg"
echo "Created dist/NexaPage-${VERSION}-macOS-arm64.dmg (development build; not notarized)."
