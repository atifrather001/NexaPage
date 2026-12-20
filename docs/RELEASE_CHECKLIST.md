# Distribution checklist

NexaPage source is MIT. The dependencies and fonts are not relicensed by MIT.
The automatic Windows workflow builds an artifact on every main push, and
creates a **draft** pre-release for matching version tags. Publishing is
deliberately separate from creating a build.

Before making any public binary release:

- Check the exact Qt/PySide/shiboken/Python/PyInstaller versions in the package.
- Include all applicable copyright, license, and third-party notices (including
  those for Qt's bundled third-party components, Python and the bootloader).
  The starter notices and font license are in assets; audit complete dependency
  notices against the actual package. Arrange the required corresponding source
  availability for LGPL components, with distribution-specific instructions.
- Validate LGPL compliance for the specific package, including user's ability to
  replace the shared libraries and debug modifications. Keep the onedir layout.
- Audit imported fonts, never include unlicensed commercial fonts.
- Test on clean Windows 11 x64 and real macOS arm64 machines: Unicode editing,
  caret selection, RTL/LTR transitions, all keyboard modes, tables, images,
  import/export, printing, font fallback, recovery, high-DPI, dark/light.
- Run automation and inspect build logs. Confirm version tag matches the source.
- The development Windows ZIP and local DMG are unsigned. Obtain signing
  credentials and notarize/sign if public distribution requires it. Do not
  commit credentials or notarization tokens to a public repository.
- Publish the draft only after testing both platforms and license review; add
  SHA-256 checksums.
- A public GitHub repository must never run untrusted pull-request code on the
  owner’s Mac Studio. Use local manual builds, not an unrestricted public
  self-hosted runner.
