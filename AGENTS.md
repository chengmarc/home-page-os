# Agent notes

## Release status

- **`2.0.3` is unreleased.** The version is bumped in `packaging/manifest.json` and `#aboutVersion` in `src/index.html`, but the extension has not been uploaded to Chrome Web Store, Edge Add-ons, or Firefox Add-ons yet.
- When `2.0.3` is released, update or remove this note (and the matching status line in `docs/RELEASING.md`) so the next agent does not carry stale status forward.
- Keep the `version` in `packaging/manifest.json` and `#aboutVersion` in `src/index.html` in sync; `python packaging/build.py` fails if they differ.
