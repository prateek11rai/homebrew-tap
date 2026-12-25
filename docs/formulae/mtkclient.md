<img src="../../assets/brew-logo.svg" align="right" width="72" alt="Homebrew Logo">

# `mtkclient`

Command-line tool for reading, backing up and flashing devices built on MediaTek chips, over USB.

---

## Overview

* **Formula Directory:** [`Formula/mtkclient/`](../../Formula/mtkclient/)
* **Upstream Source & Releases:** [github.com/bkerler/mtkclient](https://github.com/bkerler/mtkclient/releases)
* **Installed Commands:** `mtk`, `stage2`, `da_parser`, `brom_to_offs`

---

## Why This Formula Exists

1. **No official Homebrew package:** upstream ships source only and expects a manual `pip install` from a git checkout.
2. **Isolated install:** the formula builds the tool into its own Python virtual environment, so nothing is installed into a system or user interpreter.
3. **Checksum-verified sources:** the release tarball and every Python dependency are pinned by SHA-256.

---

## What Is Left Out

The graphical front end (`mtk_gui`) is not installed. It needs the Qt bindings (`pyside6`, `shiboken6`), which are several hundred megabytes; this formula is the command-line tool only.

Mounting a device as a filesystem (`mtk fs`) additionally needs a FUSE implementation on the machine. Reading and writing partitions does not.

---

## Install

```bash
brew install prateek11rai/tap/mtkclient
mtk --help
```

USB access goes through Homebrew's `libusb`, installed as a dependency. On macOS no extra driver is needed.

---

## Updating

This formula is built from source, so it is **not** in `.github/packages.json` and is not bumped by the automated workflow, which handles prebuilt per-platform archives. To bump it by hand:

1. Pick the new upstream tag, at least seven days old.
2. Update `url` and `sha256` in the formula.
3. Refresh the `resource` blocks: `brew update-python-resources prateek11rai/tap/mtkclient`, then remove `pyside6` and `shiboken6` again if they were added.
4. Verify by tap name: `brew audit --strict prateek11rai/tap/mtkclient`, then `brew install --build-from-source` and `brew test`.
