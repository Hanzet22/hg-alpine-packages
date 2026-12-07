# Alpine OSINT Collection

A modular, source-led OSINT catalog and workflow CLI for Alpine Linux.

- **Python:** orchestration, catalog management and metadata.
- **Rust:** fast local catalog search and structured output.
- **Data:** versioned JSON; offline-first, with no network calls by default.
- **Targets:** Alpine Linux aarch64 and x86_64.

The initial release is catalog-first. It does not implement private-person
tracking, credential attacks, account access or invasive personal-data lookups.
Integrations must be authorized and respect source terms, rate limits and
applicable law. Do not submit private or sensitive URLs to public scanning
services.

## Commands

```sh
osint version
osint catalog list
osint catalog search domain
```

Search reads the bundled local catalog through the Rust core. It does not
perform network requests.

## Development

```sh
cargo build --release --manifest-path rust-core/Cargo.toml
PYTHONPATH=python AOC_CATALOG=data/catalog.json python3 -m aoc.cli catalog list
PATH="$PWD/rust-core/target/release:$PATH" PYTHONPATH=python AOC_CATALOG=data/catalog.json python3 -m aoc.cli catalog search domain
python3 -m pytest tests
```

## Alpine packaging status

The APKBUILD draft is at
`aports/testing/alpine-osint-collection/APKBUILD`. The APK recipe is not yet
release-ready: a versioned source archive, verified checksum, dependency
vendoring and an actual `abuild` build are still required. No installable APK
is published yet.
