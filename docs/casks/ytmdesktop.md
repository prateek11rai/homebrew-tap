<img src="../../assets/brew-logo.svg" align="right" width="72" alt="Homebrew Logo">

# `ytmdesktop`

YouTube Music Desktop App: an open-source desktop client for YouTube Music, built on Electron.

---

## Overview

* **Cask File:** [`Casks/ytmdesktop.rb`](../../Casks/ytmdesktop.rb)
* **Upstream Homepage:** [https://ytmdesktop.github.io](https://ytmdesktop.github.io)
* **Upstream Source & Releases:** [github.com/ytmdesktop/ytmdesktop](https://github.com/ytmdesktop/ytmdesktop/releases)
* **Installed App:** `/Applications/YouTube Music Desktop App.app`

---

## Why This Cask Exists

1. **The official cask is disabled:** `homebrew/cask` shipped this app as `ytmdesktop-youtube-music`, but disabled it because the app fails Homebrew's Gatekeeper check: upstream does not sign it with an Apple Developer ID or notarise it.
2. **Upstream does not sign or package for Homebrew:** the maintainers do not pay for an Apple Developer membership to sign the app, and do not maintain external package managers; see [ytmdesktop/ytmdesktop#1755](https://github.com/ytmdesktop/ytmdesktop/issues/1755).
3. **Homebrew-managed installs:** this cask keeps checksum-verified downloads, upgrades and clean uninstalls in Homebrew instead of a manual zip download.

---

## The Notarisation Trade-off

> [!WARNING]
> Upstream releases are **not notarised** and carry only an ad-hoc code signature. macOS Gatekeeper rejects the app (`spctl --assess` reports it as invalid), and a quarantined copy shows a "damaged" or "cannot be opened" dialog.

Installing this cask means you accept running an unnotarised app. To make that work, the cask's `postflight_steps` run, once, after the app is moved into `/Applications`:

```bash
/usr/bin/xattr -dr com.apple.quarantine "/Applications/YouTube Music Desktop App.app"
```

What this does and does not change:

* It removes the `com.apple.quarantine` attribute **from this one app only**, so Gatekeeper does not block the first launch.
* It does **not** change any system-wide Gatekeeper setting, re-sign the app, or modify its contents.
* The download is still verified against the SHA-256 checksums pinned in the cask before anything is installed.

---

## Upstream Release Architecture

Upstream publishes one zip per CPU architecture on each GitHub release:

| Platform | Architecture | Archive Pattern |
| :--- | :--- | :--- |
| macOS | Apple Silicon (`arm64`) | `https://github.com/ytmdesktop/ytmdesktop/releases/download/v{version}/YouTube.Music.Desktop.App-darwin-arm64-{version}.zip` |
| macOS | Intel (`x64`) | `https://github.com/ytmdesktop/ytmdesktop/releases/download/v{version}/YouTube.Music.Desktop.App-darwin-x64-{version}.zip` |

The exact version and per-architecture SHA-256 checksums live in the cask file. To inspect the current version:

```bash
brew info --cask prateek11rai/tap/ytmdesktop
```

---

## Installation & Usage

### Install

```bash
brew install --cask prateek11rai/tap/ytmdesktop
```

### Upgrade

```bash
brew upgrade --cask prateek11rai/tap/ytmdesktop
```

The postflight runs again on every upgrade, so each new copy of the app is cleared of quarantine too.

### Uninstall

```bash
# Remove the app only
brew uninstall --cask prateek11rai/tap/ytmdesktop

# Remove the app and its settings, logs and saved state
brew uninstall --zap --cask prateek11rai/tap/ytmdesktop
```

### Verification

```bash
# Expect 0: no quarantine attribute left on the installed app
xattr -lr "/Applications/YouTube Music Desktop App.app" | grep -c com.apple.quarantine
```

---

## Bumping to a New Release

### Automated (default)

The [`bump-cask.yml`](../../.github/workflows/bump-cask.yml) workflow keeps this cask current. Twice a week:

1. A Linux job runs [`.github/scripts/cask_check.py`](../../.github/scripts/cask_check.py), which compares the cask's `version` with the upstream GitHub `releases/latest`. A newer release only qualifies once it has been public for **7 days** (release-age cooldown); until then the log says it is waiting.
2. Only when a release qualifies, a macOS job runs `brew bump-cask-pr --write-only` to rewrite `version` and both `sha256` values, then `brew style`, `brew audit --cask --strict --online`, a real `brew install --cask`, a check that the installed app has no `com.apple.quarantine` attribute, and `brew uninstall --zap --cask`.
3. If every step passes, it commits `chore(casks): bump ytmdesktop to <version>` and pushes to `main`. A normal `brew upgrade` then picks up the new version (the cask has no `auto_updates`, and the unsigned app cannot update itself).

To bump on demand, run the workflow manually from the Actions tab with `cask` set to `ytmdesktop`. Also set `version` to force a specific release; that skips discovery and the cooldown.

### Manual (fallback)

Use this if the workflow fails, for example because the release changed the app bundle:

1. Find the latest release: `brew livecheck --cask prateek11rai/tap/ytmdesktop`.
2. Download both release zips and compute their checksums:
   ```bash
   shasum -a 256 YouTube.Music.Desktop.App-darwin-arm64-<version>.zip YouTube.Music.Desktop.App-darwin-x64-<version>.zip
   ```
   Cross-check them against the `sha256:` digests shown on the GitHub release assets.
3. Update `version` and both `sha256` values in `Casks/ytmdesktop.rb`.
4. If the release changes the app bundle name, bundle identifier or minimum macOS version (`LSMinimumSystemVersion` in the app's `Info.plist`), update the `app`, `zap` and `depends_on` stanzas to match. The workflow cannot do this part.
5. Verify:
   ```bash
   brew style Casks/ytmdesktop.rb
   brew audit --cask --strict --online prateek11rai/tap/ytmdesktop
   brew install --cask prateek11rai/tap/ytmdesktop
   ```
   `brew audit --new` also reports `Signature verification failed` because of the missing notarisation. That is expected for this cask and is the reason it lives in this tap. The workflow never runs `--new`.

---

## Upstream References

* [YouTube Music Desktop App](https://ytmdesktop.github.io)
* [Notarisation discussion: ytmdesktop/ytmdesktop#1755](https://github.com/ytmdesktop/ytmdesktop/issues/1755)
