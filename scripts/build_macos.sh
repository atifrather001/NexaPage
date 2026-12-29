#!/usr/bin/env bash
# Run on the user's Mac Studio, using native Apple Silicon Python (not Rosetta).
set -euo pipefail
cd "$(dirname "$0")/.."

[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo "Run this on an Apple Silicon Mac using a native terminal."; exit 1; }
PACKAGE_ONLY=false
case "${1:-}" in
  "") ;;
  --package-only) PACKAGE_ONLY=true; shift ;;
  -h|--help) echo "Usage: bash scripts/build_macos.sh [--package-only]"; exit 0 ;;
  *) echo "Unknown argument: $1"; exit 2 ;;
esac
[[ $# -eq 0 ]] || { echo "Usage: bash scripts/build_macos.sh [--package-only]"; exit 2; }

# Prefer the supported interpreter when Python 3.15 or later is the system default.
if [[ -z "${PYTHON:-}" ]]; then
  if command -v python3.12 >/dev/null 2>&1; then
    PYTHON="$(command -v python3.12)"
  elif [[ -x /opt/homebrew/opt/python@3.12/bin/python3.12 ]]; then
    PYTHON=/opt/homebrew/opt/python@3.12/bin/python3.12
  else
    PYTHON=python3
  fi
fi
"$PYTHON" -c 'import platform,sys; assert platform.machine()=="arm64", "Use an arm64 Python"; assert (3,10)<=sys.version_info[:2]<=(3,14), "Use Python 3.10–3.14 (3.12 recommended)"'
VERSION="$("$PYTHON" -c 'from nexapage import __version__; print(__version__)')"

APP="dist/NexaPage.app"
if [[ "$PACKAGE_ONLY" == false ]]; then
  "$PYTHON" -m venv .venv
  source .venv/bin/activate
  python -m pip install -r requirements-build.txt
  python scripts/run_build_check.py --label "Automated tests" --timeout 180 -- python -m unittest discover -s tests -v
  python -m PyInstaller --noconfirm --clean --onedir --windowed --name NexaPage \
    --icon nexapage/assets/icon.icns --add-data "nexapage/assets:nexapage/assets" \
    --osx-bundle-identifier com.nexasecureai.nexapage --target-arch arm64 main.py
  # PyInstaller's command line can't set a version, and leaves 0.0.0 in the app.
  # Changing Info.plist breaks the seal, so sign the bundle again (ad hoc, as before).
  plutil -replace CFBundleShortVersionString -string "$VERSION" "$APP/Contents/Info.plist"
  plutil -replace CFBundleVersion -string "$VERSION" "$APP/Contents/Info.plist"
  codesign --force --sign - "$APP"
else
  echo "Packaging the existing app bundle without rebuilding. Use only with the matching source version."
fi
[[ -x "$APP/Contents/MacOS/NexaPage" ]] || { echo "No built app found. Run without --package-only first."; exit 1; }
file "$APP/Contents/MacOS/NexaPage" | grep -q arm64 || { echo "The existing app is not an Apple Silicon build."; exit 1; }
APP_VERSION="$(plutil -extract CFBundleShortVersionString raw "$APP/Contents/Info.plist")"
[[ "$APP_VERSION" == "$VERSION" ]] || { echo "The app says it is version $APP_VERSION, but the source is $VERSION. Run without --package-only."; exit 1; }
codesign --verify --deep --strict "$APP"
"$PYTHON" scripts/run_build_check.py --label "Packaged app smoke test" --timeout 90 -- "$APP/Contents/MacOS/NexaPage" --smoke-test

# Create the image in a unique temporary directory. Never destroy the previous
# installer until the new one has been created successfully.
mkdir -p dist
TEMP_ROOT="$(mktemp -d "$PWD/dist/.nexapage-package.XXXXXX")"
trap 'rm -rf "$TEMP_ROOT"' EXIT
STAGE="$TEMP_ROOT/stage"
mkdir "$STAGE"
ditto "$APP" "$STAGE/NexaPage.app"
ln -s /Applications "$STAGE/Applications"
cp nexapage/assets/THIRD_PARTY_NOTICES.txt "$STAGE/"
cp LICENSE "$STAGE/LICENSE.txt"

TEMP_IMAGE="$TEMP_ROOT/NexaPage.dmg"
OUTPUT="dist/NexaPage-${VERSION}-macOS-arm64.dmg"
MACOS_MAJOR="$(sw_vers -productVersion | cut -d. -f1)"

# macOS 27 deprecates hdiutil create; use diskutil image on newer systems.
# The fallback also works on older Macs. A fresh output path needs no overwrite flag.
if [[ "$MACOS_MAJOR" -ge 27 ]]; then
  if ! diskutil image create from --format UDZO --volumeName "NexaPage" "$STAGE" "$TEMP_IMAGE"; then
    echo "diskutil image create failed; trying the compatible hdiutil command."
    rm -f "$TEMP_IMAGE"
    hdiutil create -volname "NexaPage" -srcfolder "$STAGE" -format UDZO "$TEMP_IMAGE"
  fi
else
  hdiutil create -volname "NexaPage" -srcfolder "$STAGE" -format UDZO "$TEMP_IMAGE"
fi
[[ -s "$TEMP_IMAGE" ]] || { echo "DMG creation produced no image."; exit 1; }
mv -f "$TEMP_IMAGE" "$OUTPUT"
echo "Created $OUTPUT (development build; not notarized)."
