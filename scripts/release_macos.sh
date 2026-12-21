#!/usr/bin/env bash
# Native Mac Studio release preparation. Creates/uses a version tag and adds
# the verified package to the Windows workflow's draft prerelease.
# Never publishes a draft, overwrites an existing asset, or runs on Linux.
set -euo pipefail
cd "$(dirname "$0")/.."

export GH_PAGER=cat
REPO="atifrather001/NexaPage"
REMOTE_URL="https://github.com/$REPO.git"
UPLOAD_ONLY=false
case "${1:-}" in
  "") ;;
  --upload-only) UPLOAD_ONLY=true; shift ;;
  -h|--help)
    echo "Usage: bash scripts/release_macos.sh [--upload-only]"
    echo "Build, test and upload the Mac installer to a draft GitHub release."
    echo "--upload-only: resume a previous verified build from the same commit."
    exit 0 ;;
  *) echo "Unknown option: $1" >&2; exit 2 ;;
esac
[[ $# -eq 0 ]] || { echo "Unexpected arguments." >&2; exit 2; }
fail() { echo "Release stopped: $*" >&2; exit 1; }

[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] ||
  fail "Run from a native Terminal on your Apple Silicon Mac Studio."
command -v gh >/dev/null || fail "Install GitHub CLI: brew install gh"
gh auth status --hostname github.com ||
  fail "Sign in using: gh auth login --hostname github.com --web --git-protocol https"
[[ "$(gh api "repos/$REPO" --jq '.permissions.push // false')" == true ]] ||
  fail "The authenticated GitHub account must have write access to $REPO."
[[ "$(git symbolic-ref --quiet --short HEAD)" == main ]] ||
  fail "Switch to the main branch before preparing a release."
[[ -z "$(git status --porcelain --untracked-files=normal)" ]] ||
  fail "Your source checkout has local changes. Review them before releasing."
[[ "$(git config --get remote.origin.url)" =~ ^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)atifrather001/NexaPage(\.git)?$ ]] ||
  fail "Origin must point to the official NexaPage repository."
git fetch origin main
COMMIT="$(git rev-parse HEAD)"
[[ "$COMMIT" == "$(git rev-parse origin/main)" ]] ||
  fail "Your checkout differs from origin/main. Run git pull --ff-only first."

# Read the version without depending on a specific system Python installation.
VERSION="$(sed -nE 's/^__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"$/\1/p' nexapage/__init__.py)"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "Could not determine application version."
TAG="v$VERSION"
DMG="NexaPage-$VERSION-macOS-arm64.dmg"
CHECKSUM="SHA256SUMS-macOS-arm64.txt"
PROVENANCE="dist/.nexapage-$VERSION-macOS-release-commit"
WINDOWS="NexaPage-$VERSION-Windows-x64.zip"
WINDOWS_SETUP="NexaPage-$VERSION-Windows-x64-Setup.exe"
echo "Preparing $TAG ($COMMIT) for $REPO."

# Check the remote tag before building. For annotated tags, use the peeled SHA.
# Read-only fetch through HTTPS does not alter the user's git credential setup.
remote_tag="$(git ls-remote --tags "$REMOTE_URL" "refs/tags/$TAG" "refs/tags/$TAG^{}")"
if [[ -n "$remote_tag" ]]; then
  tagged_commit="$(printf '%s\n' "$remote_tag" | awk '/\^\{\}$/ { print $1; found=1 } END { if (!found && NR==1) print $1 }')"
  [[ "$tagged_commit" == "$COMMIT" ]] ||
    fail "$TAG already identifies a different source commit. Never move a release tag."
fi
if draft="$(gh release view "$TAG" --repo "$REPO" --json isDraft --jq '.isDraft' 2>/dev/null)"; then
  [[ "$draft" == true ]] || fail "$TAG is already published; create a new version instead."
  [[ -n "$remote_tag" ]] || fail "A draft exists without a matching source tag; inspect it before uploading."
fi

if [[ "$UPLOAD_ONLY" == false ]]; then
  # Discard only our provenance marker, not an old installer. A failed build
  # must never make a stale installer eligible for upload.
  rm -f "$PROVENANCE"
  bash scripts/build_macos.sh
  [[ -s "dist/$DMG" ]] || fail "The expected DMG was not produced."
  [[ "$(git rev-parse HEAD)" == "$COMMIT" && -z "$(git status --porcelain --untracked-files=normal)" ]] ||
    fail "Source changed during the build."
  hdiutil verify "dist/$DMG"
  (cd dist && shasum -a 256 "$DMG" > "$CHECKSUM")
  printf '%s\n' "$COMMIT" > "$PROVENANCE"
else
  [[ -f "$PROVENANCE" && "$(cat "$PROVENANCE")" == "$COMMIT" ]] ||
    fail "No verified build for this source commit. Run without --upload-only."
  [[ -s "dist/$DMG" && -s "dist/$CHECKSUM" ]] || fail "Expected package or checksum is missing."
fi
(cd dist && shasum -a 256 -c "$CHECKSUM")

if [[ -z "$remote_tag" ]]; then
  if git show-ref --verify --quiet "refs/tags/$TAG"; then
    [[ "$(git rev-list -n 1 "$TAG")" == "$COMMIT" ]] ||
      fail "A local tag points to another commit."
  else
    git tag "$TAG" "$COMMIT"
  fi
  echo "Pushing $TAG to trigger the tested Windows release workflow."
  # Scoped credential helper: use the existing gh login for this one push.
  # Do not persist credentials in the repo or modify global git configuration.
  GIT_TERMINAL_PROMPT=0 git -c credential.helper= \
    -c 'credential.helper=!gh auth git-credential' \
    push "$REMOTE_URL" "refs/tags/$TAG:refs/tags/$TAG"
fi

# Only the Windows workflow creates the draft. Wait for it instead of racing
# that job with a competing release creation. The Mac upload can be resumed.
echo "Waiting for the Windows release draft (up to 30 minutes)…"
ready=false
for ((attempt=1; attempt<=90; attempt++)); do
  if draft="$(gh release view "$TAG" --repo "$REPO" --json isDraft --jq '.isDraft' 2>/dev/null)"; then
    [[ "$draft" == true ]] || fail "Release was published while waiting. No files were uploaded."
    assets="$(gh release view "$TAG" --repo "$REPO" --json assets --jq '.assets[].name')"
    if grep -Fxq "$WINDOWS" <<<"$assets" && grep -Fxq "$WINDOWS_SETUP" <<<"$assets" && grep -Fxq "SHA256SUMS.txt" <<<"$assets"; then
      ready=true; break
    fi
  fi
  conclusion="$(gh run list --repo "$REPO" --workflow windows.yml --branch "$TAG" \
    --commit "$COMMIT" --event push --limit 1 --json conclusion \
    --jq '.[0].conclusion // ""' 2>/dev/null || true)"
  case "$conclusion" in
    failure|cancelled|startup_failure|timed_out|action_required)
      fail "Windows workflow ended with $conclusion. Review Actions, rerun the failed job, then use --upload-only." ;;
  esac
  echo "Still waiting for $TAG ($attempt/90)…"
  sleep 20
done
[[ "$ready" == true ]] ||
  fail "Draft not ready yet. After the Windows workflow succeeds, run with --upload-only."

# Upload non-destructively. For a resumed upload, confirm an existing asset is
# byte-identical to this verified package instead of replacing it.
VERIFY_DIR="$(mktemp -d)"
trap 'rm -rf "$VERIFY_DIR"' EXIT
for name in "$DMG" "$CHECKSUM"; do
  [[ "$(gh release view "$TAG" --repo "$REPO" --json isDraft --jq '.isDraft')" == true ]] ||
    fail "The draft has been published. Stopping without overwriting assets."
  assets="$(gh release view "$TAG" --repo "$REPO" --json assets --jq '.assets[].name')"
  if grep -Fxq "$name" <<<"$assets"; then
    gh release download "$TAG" --repo "$REPO" --pattern "$name" --dir "$VERIFY_DIR"
    cmp -s "dist/$name" "$VERIFY_DIR/$name" ||
      fail "The draft already contains a different $name; review it manually."
    echo "$name is already attached and byte-identical."
  else
    gh release upload "$TAG" "dist/$name" --repo "$REPO"
  fi
done

assets="$(gh release view "$TAG" --repo "$REPO" --json assets --jq '.assets[].name')"
for name in "$WINDOWS" "$WINDOWS_SETUP" "SHA256SUMS.txt" "$DMG" "$CHECKSUM"; do
  grep -Fxq "$name" <<<"$assets" || fail "Missing expected release asset: $name"
done
echo "Both Windows and Mac Studio packages and checksums are attached to the draft:"
gh release view "$TAG" --repo "$REPO" --json url --jq '.url'
echo "After manual platform testing and the release checklist, publish the draft in GitHub Releases."
