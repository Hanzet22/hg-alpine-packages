<p align="center">
  <img src="assets/logo.png" alt="Alpine OSINT Collection logo" width="280">
</p>

# Alpine OSINT Collection

Alpine OSINT Collection (AOC) is an online-capable registry of public-source research services, APIs, upstream CLI tools, and local processing utilities, packaged for Alpine Linux. Python provides the user-facing CLI and Rust provides the catalog/search core.

## Ported catalog

Version **0.6.0** contains **144 rewritten entries** adapted from the upstream collection across six categories:

| Category | Entries |
| --- | ---: |
| Authorized domain and web assets | 2 |
| Public web archives | 34 |
| User-provided media and content analysis | 21 |
| Open public datasets and research | 24 |
| Environmental and scientific information | 56 |
| Public-data visualization and web capture | 7 |
| **Total** | **144** |

The 144 existing IDs are retained exactly; this revision adds and removes zero entries. Every record has been rewritten and classified by access mode, network requirement, authentication expectation, execution location, and current AOC integration status. The registry distinguishes provider-hosted web services and APIs from upstream CLI/libraries, browser extensions, desktop software, and local file-processing utilities. The catalog covers authorized web assets, public archives, user-provided media, environmental data, open research datasets, and visualization. Provider services remain online sources; their APIs, credentials, quotas, terms, and availability are controlled by each provider.

## Safety and scope

AOC is a source registry and research utility, not an automated private-person search or surveillance suite. It excludes workflows for identifying or tracking private individuals, face recognition, credential discovery, leaked-data lookup, account access, and operational targeting. Domain research is limited to assets you own or are explicitly authorized to assess. Media analysis is limited to files supplied by the user or otherwise authorized media. Historical demographic sources are for aggregate archival research, not locating or profiling people. Respect source terms, privacy, sensitive-data restrictions, rate limits, and applicable law.

## Commands

```sh
osint catalog list
osint catalog list --json
osint catalog validate
osint catalog search climate
osint catalog search archive --category archives --limit 20
osint catalog search climate --format json
osint catalog search climate --format csv --output climate-results.csv
osint catalog export --format json --output catalog.json
osint catalog export --category environment --format csv --output environment.csv
osint catalog export --format txt
osint catalog show internet-archive
osint catalog show internet-archive --json
osint version
```

Search uses deterministic relevance scoring over names, identifiers, categories, descriptions, and access metadata. Results sort by score and then name for stable output. JSON, CSV and readable TXT output can be written to stdout or a local file. Export supports the full catalog or one category. The registry identifies online-capable sources and provider requirements; it does not misrepresent a catalog record as a live connector. AOC's current CLI searches and exports its registry locally, while network retrieval is performed by the selected upstream provider or tool. Direct provider adapters must be implemented and marked separately before AOC can claim to invoke them.

## Provenance and licensing

The catalog retains upstream repository, commit, license, sync date, and curation-policy metadata in `data/catalog.json`. It is adapted from [Cyber Detective's OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection), licensed under GPL-3.0. The upstream license is preserved at [LICENSES/GPL-3.0.txt](../../LICENSES/GPL-3.0.txt). Names, URLs, descriptions, trademarks, and service terms remain attributable to their respective providers. This is a curated port, not an upstream mirror.

## Development

- Python CLI: `python/aoc`
- Catalog: `data/catalog.json`
- Rust search/export core: `rust-core`
- Catalog tests: `tests`
- Project logo: `assets/logo.png`

Run Python checks with `python -m pytest tests`. Run Rust checks with `cargo fmt --check` and `cargo test --locked` from `rust-core`.

## Alpine package status

The APKBUILD is a packaging candidate. CI builds for aarch64 and x86_64; no public APK repository or release is created by this branch.
