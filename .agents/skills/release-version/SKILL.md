---
name: release-version
description: Use when preparing, tagging, publishing, or verifying a meant.sh release or updating its Homebrew formula
---

# Release a new version

## Overview

Release only with explicit owner approval. Keep the version commit isolated, the tag immutable, and the Homebrew source identical to the GitHub tag archive.

## Release checklist

1. **Choose the version.** Review commits and tags since the last release. Follow [Semantic Versioning](https://semver.org/). A new feature raises MINOR, such as 0.6.0 to 0.7.0. A breaking change raises MAJOR, such as 0.7.0 to 1.0.0. A renamed setting, changed default, or different command-confirmation key is breaking. Only fixes and changes the user can't see raise PATCH. Do not ask for approval again when the owner already requested this release.

2. **Prepare `main`.** Commit and merge every other change first. Require a clean, current `main` and no existing local or remote tag for the chosen version. Run the suites in [the test guide](../../../tests/README.md); stop on failure.

3. **Make the version-only commit.** Change only `MEANT_VERSION` in `meant.plugin.zsh`. The commit message is exactly the version, including `v`. For example, for version 0.4.0:

   ```sh
   git add meant.plugin.zsh
   git diff --cached --check
   git diff --cached
   git commit -m "v0.4.0"
   ```

   The cached diff must contain no other change.

4. **Tag and publish together.** Tag that exact version commit and push the commit and tag in one command:

   ```sh
   git tag v0.4.0
   git push origin main v0.4.0
   ```

5. **Update Homebrew.** Wait for GitHub to serve the tag archive; it can take a minute. Download `https://github.com/meant-sh/meant/archive/refs/tags/v0.4.0.tar.gz` and compute its SHA-256 with `shasum -a 256`. Never hash a locally created archive.

   In a clean checkout of [meant-sh/homebrew-tap](https://github.com/meant-sh/homebrew-tap), update only `url` and `sha256` in `Formula/meant.rb`. Commit as `Update meant to 0.4.0` and push the tap change.

6. **Verify the installed release.** Run `brew update` so Homebrew sees the new tap commit. Use `brew install meant-sh/tap/meant`, or `brew reinstall meant-sh/tap/meant` when already installed. Run:

   ```sh
   brew test meant-sh/tap/meant
   /usr/bin/grep 'MEANT_VERSION=' "$(brew --prefix meant)/share/meant/meant.plugin.zsh"
   ```

   The grep result must show the released version. `meant` is a zsh function, not a standalone executable. Do not use noninteractive `zsh -fc` sourcing as a version smoke test because the plugin loads only in an interactive shell with ZLE.

## If a published release is broken

Never move, delete, or reuse a pushed tag. Commit the fix, run the tests, and release a new PATCH version through the same checklist. Homebrew and other users download releases by tag.
