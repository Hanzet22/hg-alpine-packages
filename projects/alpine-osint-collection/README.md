<p align="center">
  <img src="assets/logo.png" alt="Alpine OSINT Collection logo" width="280">
</p>

# Alpine OSINT Collection

Alpine OSINT Collection (AOC) is an offline-first, curated directory of public research resources with a small Python CLI and Rust search core.

## Current scope

The catalog is intentionally limited to:
- domain and web-asset research for assets you own or are authorized to assess;
- historical public web content and archives;
- metadata inspection of media supplied by the user;
- open government, scientific, and environmental datasets.

It is a catalog and local search utility, not an automated people-search or surveillance suite. It does not include workflows for identifying or tracking private individuals, face recognition, credential discovery, leaked-data lookup, or operational military tracking. Respect source terms, privacy, sensitive-data restrictions, and applicable law.

## Upstream attribution

The initial curated catalog is adapted from [Cyber Detective's OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection), upstream commit `bc0d81924d678b4fb5347e5fed86947098d866e1`, licensed under GPL-3.0-only. The upstream license is preserved at [LICENSES/GPL-3.0.txt](../../LICENSES/GPL-3.0.txt). AOC entries are selected and rewritten; this is not a mirror of the upstream repository. Each external service retains its own terms and policies.

## Commands

```sh
osint catalog list
osint catalog validate
osint catalog search domain
osint version
```

Search reads the local JSON catalog and does not make network requests. External services are opened or used separately by the operator.

## Development

- Python package source: `python/aoc`
- Catalog: `data/catalog.json`
- Rust search core: `rust-core`
- Catalog tests: `tests`
- Project logo: `assets/logo.png`

Run Python checks with `python -m pytest tests`. Run Rust checks with `cargo fmt --check` and `cargo test --locked` from `rust-core`.

## Alpine package status

The APKBUILD is a packaging candidate, not yet a published APK. The CI pipeline generates and commits the Cargo lockfile on branch pushes. A versioned source tag, generated SHA-512 checksum, and real `abuild -r` builds for both declared architectures are still required before publishing an installable APK. No APK artifact is published by this branch yet.
