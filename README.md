<p align="center">
  <img src="assets/banner.svg" alt="prateek11rai/tap Homebrew Tap" width="100%">
</p>

<p align="center">
  <a href="https://brew.sh"><img src="https://img.shields.io/badge/Homebrew-Tap-FBBF24?style=flat-square&logo=homebrew&logoColor=black" alt="Homebrew Tap"></a>
  <img src="https://img.shields.io/badge/Platform-macOS%20(arm64%20%7C%20x86__64)-0f172a?style=flat-square&logo=apple&logoColor=white" alt="macOS Supported">
  <img src="https://img.shields.io/badge/Integrity-SHA--256%20Verified-10b981?style=flat-square" alt="SHA-256 Verified">
</p>

---

Personal Homebrew tap for custom formulae, casks, and standalone binary distributions that lack official upstream packaging in `homebrew/core`.

---

## Adding the Tap

Add this tap to your local Homebrew installation:

```bash
brew tap prateek11rai/tap
```

You can also install packages directly without tapping first using the single-slash shorthand:

```bash
brew install prateek11rai/<formula>
```

---

## Available Packages

### Formulae

| Formula | Description | Documentation |
| :--- | :--- | :--- |
| **`antigravity-acp`** | Google Antigravity Agent Client Protocol (ACP) server daemon | [Documentation](docs/formulae/antigravity-acp.md) |
| **`mtkclient`** | MediaTek flashing and partition backup tool (command-line only) | [Documentation](docs/formulae/mtkclient.md) |

*(Version-pinned streams like `<formula>@<version>` are available for supported packages; see individual package documentation).*

### Casks

| Cask | Description | Documentation |
| :--- | :--- | :--- |
| **`ytmdesktop`** | YouTube Music Desktop App (unnotarised upstream; quarantine cleared on install) | [Documentation](docs/casks/ytmdesktop.md) |

---

## Managing in Dotfiles (`Brewfile`)

To declare packages from this tap in your machine's `Brewfile`:

```ruby
# Tap declaration
tap "prateek11rai/tap"

# Formula
brew "antigravity-acp"

# Cask
cask "ytmdesktop"
```

Apply changes on any machine with:

```bash
brew bundle
```

---

## Automated Version Bumping

This repository uses a generic version bumper and CI testing workflow ([`.github/workflows/bump-formula.yml`](.github/workflows/bump-formula.yml)) powered by [`.github/packages.json`](.github/packages.json).

It runs Mondays and Thursdays (the second slot is a retry). When triggered:
1. A Linux job runs `bump.py --check`, which probes the vendor CDN without downloading or writing anything. If nothing is new, the run ends there and no macOS runner is used.
2. Otherwise a macOS job downloads the vendor artifacts, calculates their SHA-256 checksums, and updates the formula files (`Formula/.../*.rb`) and package registry.
3. Strict Homebrew checks (`brew audit --strict`, `brew install --build-from-source` and `brew test`, by tap name) run on the macOS runner.
4. Verified changes are automatically committed directly to `main`. Documentation remains evergreen and untouched.

Casks have their own workflow, [`.github/workflows/bump-cask.yml`](.github/workflows/bump-cask.yml). A Linux job checks each cask's upstream GitHub release, applying a 7-day release-age cooldown. Only when a release qualifies does a macOS job rewrite the cask, audit it, install it, assert the app is not quarantined, uninstall it, and push the bump to `main`.

---

## Repository Guide

For development rules, packaging conventions, and guidelines on how to add new formulae or casks, refer to [`.agents/AGENTS.md`](.agents/AGENTS.md).
