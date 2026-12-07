<p align="center">
  <img src="assets/logo.png" alt="Alpine OSINT Collection logo" width="280">
</p>

# Alpine OSINT Collection

Alpine OSINT Collection (AOC) is an offline-first public-source research directory with a Python CLI and Rust search core, packaged for Alpine Linux.

## Ported catalog

Version **0.5.0** contains **144 curated entries** adapted from the upstream collection across six categories:

| Category | Entries |
| --- | ---: |
| Authorized domain and web assets | 2 |
| Public web archives | 34 |
| User-provided media and content analysis | 21 |
| Open public datasets and research | 24 |
| Environmental and scientific information | 56 |
| Public-data visualization and web capture | 7 |
| **Total** | **144** |

The upstream import is based on the complete README at commit `bc0d81924d678b4fb5347e5fed86947098d866e1`. Version 0.5.0 also adds six independently reviewed public-data references: Microsoft Planetary Computer, Copernicus Data Space, NASA Earthdata, NOAA NCEI, OpenAQ, and Open Geospatial Data Catalogs. GBIF was already present in the original catalog. These supplemental references are recorded separately in the catalog metadata. It imports public environmental/scientific resources, open datasets, archives, user-provided media analysis, and public visualization/capture resources. The source list is much larger than a single executable application; external services remain external links and are not bundled or automatically invoked.

## Safety and scope

AOC is a catalog and local search utility, not an automated people-search or surveillance suite. It excludes workflows for identifying or tracking private individuals, face recognition, credential discovery, leaked-data lookup, account access, and operational military tracking. Domain research is limited to assets you own or are explicitly authorized to assess. Media analysis is limited to files supplied by the user. Respect source terms, privacy, sensitive-data restrictions, and applicable law.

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

Search uses deterministic local relevance scoring: exact identifiers and names rank above category and description matches, with token matches used as tie-breaking signal. Results sort by score and then name for stable output. JSON, CSV and readable TXT output can be written to stdout or a local file. Export supports the full catalog or one category.

All catalog listing, detail, export, and validation commands read local JSON data. Search and export are delegated to the local Rust core. No command makes network requests; external services remain separate links for an operator to evaluate and open manually.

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
