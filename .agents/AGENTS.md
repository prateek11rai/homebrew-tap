# AGENTS.md — Repository Operating Guide

System instructions and conventions for AI agents and maintainers working in this repository (`prateek11rai/homebrew-tap`).

---

## 1. Repository Purpose & Scope

This repository is a personal, public GitHub-hosted **Homebrew Tap** (`prateek11rai/tap`).  
Its primary purpose is to package, distribute, and maintain custom formulae, casks, and standalone binary releases that:
1. Lack official upstream packaging in `homebrew/core` or `homebrew/cask`.
2. Require direct binary downloads from vendor CDNs while preserving system integrity (checksum validation, automated PATH management, clean uninstalls).
3. Support local developer environments and workflows across agent runtimes and modern developer tooling.

---

## 2. Directory Layout & Architecture

Agents must adhere strictly to Homebrew's directory structure:

```text
homebrew-tap/
├── .agents/
│   └── AGENTS.md                    # Agent instructions and repository conventions (this file)
├── .github/
│   ├── packages.json                # Package registry & artifact template metadata
│   ├── scripts/
│   │   └── bump.py                  # Generic Python script for SHA-256 calculation & formula updating
│   └── workflows/
│       └── bump-formula.yml         # GitHub Actions workflow: audit, build, test & direct push to main
├── assets/                          # Repository visuals (banner.svg, brew-logo.svg)
├── Formula/                         # Command-line tools, headless daemons, and standalone binaries
│   └── <package-name>/              # Grouped package folder
│       ├── <package-name>.rb        # Default / latest stable formula (symlinked to bin)
│       └── <package-name>@<ver>.rb  # Pinned minor versioned formula (marked keg_only)
├── Casks/                           # GUI macOS applications (.app bundles, DMGs, PKGs)
│   └── <cask-name>.rb               # One file per cask, flat (e.g. ytmdesktop.rb)
├── docs/                            # In-depth package documentation
│   ├── formulae/
│   │   └── <package-name>.md        # Architecture, upstream CDN patterns, verification, client setup
│   └── casks/
│       └── <cask-name>.md           # App, trade-offs, install/uninstall, manual bump steps
├── .gitignore                       # Standard Homebrew tap ignores
└── README.md                        # Lean public entrypoint: tap instructions, package list, dotfiles setup
```

---

## 3. Evergreen Documentation Standard (Zero Documentation Maintenance on Bumps)

To maintain simplicity, eliminate documentation staleness, and prevent fragile regex automation:

1. **Only Primary Packages in `README.md`:**  
   The `README.md` package table only indexes the **main package identifier** (e.g. `antigravity-acp`). It does **not** list individual version variants (`@1.4`, `@1.5`).
2. **Generic Formula Documentation:**  
   Individual package docs in `docs/formulae/<package>.md` document the tool's architecture, upstream CDN patterns, installation commands, and client integration. They do not hardcode transient patch versions or version tables.
3. **No Markdown Updates During Version Bumps:**  
   The automated version bump script (`bump.py`) and workflow (`bump-formula.yml`) **never edit markdown files**. They strictly modify:
   * The formula Ruby code files (`Formula/<package>/*.rb`)
   * The metadata manifest (`.github/packages.json`)
4. **Inspecting Live Versions:**  
   Users inspect current installed and available versions using standard Homebrew commands:
   ```bash
   brew info prateek11rai/<formula>
   ```

---

## 4. Formula Organization & Versioning Standards

### Grouping in `Formula/<package-name>/`
Formulas are organized into package subdirectories under `Formula/`. Homebrew scans `Formula/**/*.rb` recursively.

### Default vs. Versioned Formulas
* **Default formula (`Formula/<package>/<package>.rb`):**  
  * Tracks the newest stable release.  
  * Class name: standard CamelCase (e.g. `class AntigravityAcp < Formula`).  
  * Symlinked into `/opt/homebrew/bin/`.
* **Versioned formula (`Formula/<package>/<package>@<ver>.rb`):**  
  * Pinned to a major or minor branch (e.g. `@1.4`).  
  * Class name: Homebrew converts `@` to `AT` (e.g. `class AntigravityAcpAT14 < Formula`).  
  * **Must include `keg_only :versioned_formula`** to prevent binary filename collisions.

### Minor Version Lifecycle:
* **Patch releases (e.g. `1.4.1` → `1.4.2`):** Updates the active minor branch (`@1.4`) in place alongside the default formula.
* **New Minor releases (e.g. `1.5.0`):** The previous minor branch (`@1.4`) is preserved permanently in the repo. A new formula (`@1.5`) is generated automatically, and the default formula is bumped to the new version.

---

## 5. Automated Version Bumping & Testing Workflow

This repo includes a fully automated version bumper framework:

### Registry: `.github/packages.json`
Every package managed by the bumper has an entry like this (`current_version` is maintained by the bumper; `{version}` is substituted into every template):
```json
{
  "name": "<package-name>",
  "description": "<one-line description>",
  "formula_path": "Formula/<package-name>/<package-name>.rb",
  "current_version": "<x.y.z>",
  "version_check": {
    "type": "cdn_url_probe",
    "url_template": "https://<cdn>/<path>-{version}-darwin-arm64.zip"
  },
  "artifacts": {
    "darwin_arm64":  { "url_template": "...{version}..." },
    "darwin_x86_64": { "url_template": "...{version}..." },
    "linux_arm64":   { "url_template": "...{version}..." },
    "linux_x86_64":  { "url_template": "...{version}..." }
  }
}
```
`darwin_arm64` and `darwin_x86_64` are required; the `linux_*` entries are optional. `version_check.url_template` is the URL probed for newer versions (falls back to `darwin_arm64`).

### Script: `.github/scripts/bump.py`
* `--check`: read-only. Probes the vendor CDN (HTTP HEAD) for newer patch/minor/major versions and writes `updated=true|false` and `bumps=<json>` to `$GITHUB_OUTPUT`; downloads nothing and writes no files. With `--package` and `--version` it skips discovery.
* `--auto` / `--package [--version] [--formula-path]`: downloads the vendor archives, computes official `sha256` checksums, and updates the target `.rb` formula with the new version, URLs and checksums.
* Auto-creates new `@minor` branches if a new minor release is detected.
* Updates `current_version` in `.github/packages.json`.
* Offline tests: `python3 -m unittest discover -s .github/scripts` (`test_bump.py`).

### GitHub Actions: `.github/workflows/bump-formula.yml`
Runs Mondays and Thursdays at 05:43 UTC (Thursday is the retry slot) and on manual dispatch, in a `bump-formula` concurrency group. Top-level `permissions: {}`.
1. **`check` job (ubuntu, `contents: read`):** validates the dispatch inputs (passed only through `env:`), then runs `bump.py --check`. A week with no new version stops here and never queues a macOS runner.
2. **`bump-and-test` job (`macos-latest`, `contents: write`, only when `check` reports `updated=true`):** runs `bump.py` for real with the same inputs, links the checkout as the `prateek11rai/tap` tap and `brew trust`s it, then for every changed formula:
   ```bash
   brew audit --strict prateek11rai/tap/<formula>
   brew install --build-from-source prateek11rai/tap/<formula>
   brew test prateek11rai/tap/<formula>
   brew uninstall prateek11rai/tap/<formula>
   ```
   Formulae are addressed by tap name, because current Homebrew rejects file paths.
3. **Direct Push to `main`:** if and only if every check passes, it stages only `Formula/` and `.github/packages.json`, commits `chore(formulae): automated weekly version bump` as `github-actions[bot]`, and pushes to `main`.
4. `macos-latest` is GitHub's floating label and moves to new macOS images on its own; don't pin a versioned label.

### Cask Bumper: `.github/workflows/bump-cask.yml`
Separate from the formula bumper; casks are **not** listed in `.github/packages.json`.
1. **`check` job (ubuntu, `contents: read`):** `.github/scripts/cask_check.py` (stdlib only, tests in `test_cask_check.py`) reads each `Casks/*.rb` `version` and GitHub release `url`, and queries `releases/latest`. A newer release qualifies only after `COOLDOWN_DAYS` (7). Casks whose url is not a GitHub release are skipped with a warning.
2. **`bump` job (macOS, `contents: write`, only when something qualifies):** `brew bump-cask-pr --write-only --no-audit --no-style --version <v>`, then `brew style`, `brew audit --cask --strict --online` (never `--new`), `brew install --cask`, a zero-`com.apple.quarantine` assertion on every installed app (a rule for all casks in this tap), `brew uninstall --zap --cask`, and one `chore(casks): bump <token> to <version>` commit per cask, pushed to `main`.
3. Manual runs take optional `cask` and `version` inputs (`version` forces a release and skips the cooldown). Inputs reach scripts only through `env:` and are validated.
4. Runs Mondays and Thursdays at 07:17 UTC, in a `bump-cask` concurrency group. The `check` job runs the script unit tests first.

---

## 6. Confidentiality & Public Repository Boundary

> [!IMPORTANT]
> This is a **public open-source repository**.  
> **Never include internal company project names, proprietary tool references, internal hostnames, or private credentials** in public documentation, commit messages, or formulas.  
> Always use generic, standard terminology such as:
> * *"ACP client editors and developer tools"*
> * *"External agent runtimes and orchestrators"*
> * *"Language and agent server protocol daemons"*

---

## 7. Protocol for Adding a New Package

When adding a new package to the tap:
1. Create `Formula/<package-name>/<package-name>.rb`.
2. Add the package definition to `.github/packages.json`.
3. Add the package name to `.github/workflows/bump-formula.yml` input dropdown.
4. Verify local syntax: `ruby -c Formula/<package-name>/<package-name>.rb`.
5. Create `docs/formulae/<package-name>.md` (without hardcoding version numbers).
6. Add single package row to the index table in `README.md`.
7. Verify by tap name (path audits are disabled in current Homebrew): `brew audit --strict prateek11rai/tap/<package-name>`.

### Adding a Cask

Casks are GUI apps and follow Homebrew cask conventions, not the formula steps above:
1. Create `Casks/<cask-name>.rb` (flat, no subfolder). Check the token is free first: `brew info --cask <token>`.
2. Read the real bundle name, bundle id and `LSMinimumSystemVersion` from the downloaded app's `Info.plist`; base the `app`, `zap` and `depends_on` stanzas on those, and confirm the `zap` paths by launching the app once.
3. Compute each arch's `sha256` from the downloaded release assets and cross-check them against the upstream digests.
4. Use `postflight_steps` (not a `postflight` block) for post-install actions; Homebrew 7 deprecates the block form.
5. Do **not** add casks to `.github/packages.json` (formula-only). Casks whose `url` is a GitHub release download are bumped automatically by `bump-cask.yml`; other casks are skipped with a warning and need manual bumps. Document the automated flow and the manual fallback in the cask's doc.
6. Create `docs/casks/<cask-name>.md` (evergreen) and add a row to the README "Casks" table.
7. Verify by tap name: `brew style Casks/<cask-name>.rb`, `brew audit --cask --strict --online prateek11rai/tap/<cask-name>`, then a real `brew install --cask` and `brew uninstall --zap --cask`.
