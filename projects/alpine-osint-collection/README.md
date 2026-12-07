# Alpine OSINT Collection

A modular, source-led OSINT catalog and workflow CLI for Alpine Linux.

- Python: orchestration, catalog management and metadata.
- Rust: fast local catalog search and structured output.
- Data: versioned JSON; offline-first, with no network calls by default.
- Initial targets: Alpine Linux aarch64 and x86_64.

The initial release is catalog-first. It does not implement private-person tracking,
credential attacks, account access or invasive personal-data lookups. Integrations
must be authorized and respect source terms, rate limits and applicable law.

## Development
    cargo build --release --manifest-path rust-core/Cargo.toml
    PYTHONPATH=python AOC_CATALOG=data/catalog.json python3 -m aoc.cli catalog list
    PATH="$PWD/rust-core/target/release:$PATH" PYTHONPATH=python AOC_CATALOG=data/catalog.json python3 -m aoc.cli catalog search domain

The Alpine recipe is at aports/testing/alpine-osint-collection/APKBUILD.
Actual abuild validation and APK builds are pending.
