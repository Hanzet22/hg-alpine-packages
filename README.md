# HG Alpine Packages

Custom Alpine Linux packages maintained by Hanzet22.

## Packages

| Package | Version | Description |
|---|---|---|
| hg-hello | 1.0.0-r0 | Hello-world utility |
| alpine-osint-collection | 0.7.0-r5 | Python + Rust public-source registry and research CLI |

## Alpine OSINT Collection

Alpine OSINT Collection (AOC) is a functional OSINT research suite for Alpine Linux with 50 sector entry points, **83 provider/source records**, **82 executable adapter integrations**, and one reference-only provider. Its Python runtime and Rust catalog core provide bounded read-only public-source collection, local document/data processing, provenance-aware output, catalog search and export. The catalog currently contains **168 entries**, including 25 supplemental public-data references. No provider is Production-approved until separately validated and reviewed.

The catalog distinguishes remote services from local tools and records access, network, authentication, execution, and integration status. Seven high-risk taxonomy sectors remain isolated from Production by default; private-person lookup, credential discovery, leak searches, covert tracking, and deceptive-account workflows are excluded. Use only public sources and assets you own or are explicitly authorized to assess. AOC is not intended for private-person tracking, identity inference, credential discovery, leaked-data lookup, or targeting.

The first non-science expansion tranche adds a bounded Open Prices commerce adapter alongside Open Food Facts. The next expansion wave includes Company Intelligence, Banking, Brand/Trademark, Tender, Fact-checking, Social Media and Data Analysis; this is a roadmap, not a claim of exhaustive sector research. Recent public-data adapters include NASA POWER Daily Point (coarse coordinates, explicit parameters, bounded 31-day windows), Open-Meteo Air Quality (coarse point forecasts with pollutant allowlists and CAMS attribution), and the UK Office for National Statistics Beta API (dataset catalogue and safe dataset metadata only). Existing public-data integrations include World Bank Indicators, Eurostat, OECD SDMX, Bank of Canada Valet, MET Norway Frost, NOAA CDO, and others. Provider terms, quotas, attribution and licensing remain source-specific.

Project documentation and source code are maintained in `projects/alpine-osint-collection/`; the Alpine package recipe is in `aports/testing/alpine-osint-collection/`.

## Build and CI

The AOC package recipe targets `aarch64` and `x86_64`. GitHub Actions validates the catalog, Python CLI, Rust core, APKBUILD metadata, pinned source checksum, Alpine smoke behavior, and package builds for both architectures. CI artifacts are temporary workflow outputs, not a published APK repository or release.

Build the package in an Alpine Linux environment with `abuild`.

## License

See [LICENSE](LICENSE) for the repository license and the AOC project directory for upstream attribution and license details.
