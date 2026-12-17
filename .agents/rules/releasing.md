---
description: How to version, tag and release meant.sh. Use when bumping the version, creating a release or tag, or writing commit messages
alwaysApply: true
---

# Releasing a version

The git history is the changelog. Someone should be able to scan it and see what changed between two versions.

## When you choose the version number

Use [semantic versioning](https://semver.org), written as `MAJOR.MINOR.PATCH`.

- Raise MAJOR when a user has to change something to keep meant.sh working as it did. Examples are a renamed or removed setting, a changed default, or a different key to confirm a command.
- Raise MINOR for a new feature that doesn't affect existing setups, such as a new provider.
- Raise PATCH for a fix.

Before 1.0.0, raise MINOR where you would raise MAJOR, and PATCH for everything else.

## When you release

Ask the owner before you release. Then:

1. Commit all other changes first, and run the tests.
2. Change the version number in a commit of its own, with nothing else in it. Use the version as the whole message, like `v0.2.0`.
3. Tag that commit with the same name.
4. Push the commit and the tag together.

```sh
git commit -am "v0.2.0"
git tag -a v0.2.0 -m "v0.2.0"
git push --follow-tags
```

Keep the version number in one place in the code. Never change it in any other kind of commit.

Never move or reuse a tag after it is pushed. If a release is broken, fix it and release a new PATCH version.

## When you write other commits

Put one change in each commit. Say what changed for the user, like "Skip providers without a key quietly", not "Update files" or "Fix review comments".

To see what changed between two versions:

```sh
git log --oneline v0.1.0..v0.2.0
```
