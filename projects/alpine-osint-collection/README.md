<p align="center">
  <img src="assets/logo.png" alt="Alpine OSINT Collection logo" width="280">
</p>

# Alpine OSINT Collection

Alpine OSINT Collection (AOC) is an offline-first public-source research directory with a Python CLI and Rust search core, packaged for Alpine Linux.

## Ported catalog

Version **0.3.0** contains **138 curated entries** adapted from the upstream collection across six categories:

| Category | Entries |
| --- | ---: |
| Authorized domain and web assets | 2 |
| Public web archives | 34 |
| User-provided media and content analysis | 21 |
| Open public datasets and research | 23 |
| Environmental and scientific information | 51 |
| Public-data visualization and web capture | 7 |
| **Total** | **138** |

The port is based on the complete upstream README at commit `bc0d81924d678b4fb5347e5fed86947098d866e1`. It imports public environmental/scientific resources, open datasets, archives, user-provided media analysis, and public visualization/capture resources. The source list is much larger than a single executable application; external services remain external links and are not bundled or automatically invoked.

## Safety and scope

AOC is a catalog and local search utility, not an automated people-search or surveillance suite. It excludes workflows for identifying or tracking private individuals, face recognition, credential discovery, leaked-data lookup, account access, and operational military tracking. Domain research is limited to assets you own or are explicitly authorized to assess. Media analysis is limited to files supplied by the user. Respect source terms, privacy, sensitive-data restrictions, and applicable law.

## Commands

```sh
osint catalog list
osint catalog list --json
osint catalog validate
osint catalog search climate
osint catalog search archive --category archives --limit 20
osint catalog show internet-archive
osint catalog show internet-archive --json
osint version
```

All catalog listing, detail, and validation commands read local JSON data. Search is delegated to the local Rust core. No command makes network requests; external services remain separate links for an operator to evaluate and open manually.

## Upstream attribution and licensing

The catalog is adapted from [Cyber Detective's OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection), licensed under GPL-3.0. The upstream license is preserved at [LICENSES/GPL-3.0.txt](../../LICENSES/GPL-3.0.txt). Names, URLs, descriptions, trademarks, and service terms remain attributable to their respective providers. This is a curated port, not an upstream mirror.

## Development

- Python package source: `python/aoc`
- Catalog: `data/catalog.json`
- Rust search core: `rust-core`
- Catalog tests: `tests`
- Project logo: `assets/logo.png`

Run Python checks with `python -m pytest tests`. Run Rust checks with `cargo fmt --check` and `cargo test --locked` from `rust-core`.

## Alpine package status

The APKBUILD is a packaging candidate. CI builds for aarch64 and x86_64; no public APK repository or release is created by this branch.
