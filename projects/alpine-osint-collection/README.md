<p align="center">
  <img src="assets/logo.png" alt="Alpine OSINT Collection logo" width="280">
</p>

# Alpine OSINT Collection

Alpine OSINT Collection (AOC) is a functional OSINT research suite for Alpine Linux: 50 sector entry points, read-only public-source adapters, local evidence processing, provenance-aware output, and a searchable source catalog. Python provides the sector runtime and user-facing CLI; Rust provides the catalog/search core.

## Ported catalog

Catalog baseline **0.7.0** contains **168 entries** across six categories, including the retained upstream-derived set and a new curated public-data extension:

| Category | Entries |
| --- | ---: |
| Authorized domain and web assets | 2 |
| Public web archives | 35 |
| User-provided media and content analysis | 22 |
| Open public datasets and research | 35 |
| Environmental and scientific information | 65 |
| Public-data visualization and web capture | 9 |
| **Total** | **168** |

The original 144 retained IDs remain unchanged; the NWS API and the curated public-data extension are supplemental. Every record has been rewritten and classified by access mode, network requirement, authentication expectation, execution location, and current AOC integration status. The registry distinguishes provider-hosted web services and APIs from upstream CLI/libraries, browser extensions, desktop software, and local file-processing utilities. The catalog covers authorized web assets, public archives, user-provided media, environmental data, open research datasets, archival catalog search, television metadata, and visualization. The new curated extension adds earthquake event data, forest and protected-area datasets, country-level statistics, scholarly metadata, research repositories, and general-purpose map data. Provider services remain online sources; their APIs, credentials, quotas, terms, and availability are controlled by each provider.

## Full-sector porting

All **50 upstream top-level sectors** now have dedicated repository modules under `sectors/`. The public modules are in `sectors/public/`; seven high-risk taxonomy modules are retained in `sectors/restricted/` and excluded from Production by default. Every module has a `sector.json` contract and a sector-specific README, with shared ingestion and provider-manifest schemas under `sectors/_shared/`.

The porting index is `data/sector-porting.json`. Official API, standard, format, library, and policy documentation for every top-level sector is indexed in `data/sector-documentation.json` (documentation references are not dataset licenses or executable adapters). The provider registry `data/provider-porting.json` now maps 83 source records across 43 public sectors: 82 executable adapter integrations and one reference-only source. The single reference-only record is defensive privacy education, not an executable adapter; no provider is Production-approved. It distinguishes module-level porting from source/provider imports, executable adapters, and Production approval. Sector-specific source references remain in `data/sector-references.json`; shared metadata standards and ingestion references are in `data/ingestion-standards.json`.

The shared ingestion model uses W3C DCAT 3 for cross-catalog metadata, PROV-O for provenance, OpenAPI for API descriptions, DCAT-US for compatible government catalogs, and SPDX identifiers for license metadata where applicable. Domain-specific provider payloads remain intact rather than being flattened into one universal schema.

**Porting scope:** 50/50 sector modules represented. **Not claimed:** all upstream links imported, all providers implemented, or all modules approved for Production. The restricted tree preserves high-risk sector representation without shipping operational private-person, credential, identity, leak-search, or deception workflows.

## Executable sector runtime (0.8.0)

All 50 sector IDs now have executable entry points. Run `osint sector list` or `osint sector run <sector-id> <query> --limit 20`. For software license metadata, use `osint sector run toolkits spdx:MIT --limit 10` or search by license name with `spdx:Apache`. For published public-repository supply-chain posture, use `osint sector run toolkits scorecard:ossf/scorecard`; Scorecard values are heuristic signals, not a security verdict. The runtime includes bounded, read-only public API adapters and preserves provider provenance. Local analysis accepts user-supplied files and records UTC collection time and a query digest.

WHO AFRO aggregate health indicators and USAspending public award metadata are now available through these selectors:

osint sector run science 'eurostat:demo_r_d3dens|geoLevel=aggregate|last=3' --limit 10
osint sector run science 'eurostat:nama_10_gdp|geo=DE|since=2020|until=2024' --limit 10
```sh
osint sector run science whoafro:indicators:malaria --limit 10
osint sector run science 'whoafro:data:dpc_who_gho_malaria|MALARIA_CONF_CASES|Y/2020/2024' --limit 10
osint sector run tender-shipment 'usaspending:renewable energy' --limit 10
```

Examples:

```sh
osint sector run trends-news "renewable energy policy"
osint sector run science "perovskite solar cells"
osint sector run maintainer-projects "alpine linux"
osint sector run files ./research-notes.txt
osint sector run data-analysis ./public-dataset.csv
osint sector run passwords 'sample:TEST_ONLY_Example123!' --limit 1
osint sector run contact-and-leak-search ./my-owned-repository-file
osint sector run audio "ambient electronic recording" --limit 10
osint sector run video "public science lecture" --limit 10
osint sector run real-estate CA --limit 10
osint sector run real-estate hud:CA --limit 10
osint sector run brand-trademark "markLiteralText:EXAMPLE" --limit 10
osint sector run streaming movie:Arrival@ID --limit 10
osint sector run streaming tv:Severance@US --limit 10
osint sector run tv-radio "name:ambient" --limit 10
osint sector run domain-ip-links example.org --limit 10
osint sector run maps-geolocation-transport 'usgs:2026-11-01,2026-12-01,4.0' --limit 10
osint sector run maps-geolocation-transport 'nws:forecast:37.77,-122.42' --limit 5
osint sector run maps-geolocation-transport 'openmeteo:37.77,-122.42|2026-11-01,2026-11-07' --limit 7
osint sector run datasets 'govinfo:federal API' --limit 10
osint sector run files 'tika:/path/to/document.pdf' --limit 10
osint sector run files 'arrow:/path/to/input.csv|/path/to/output.arrow' --limit 10
osint sector run data-analysis 'duckdb:/path/to/data.csv' --limit 20
osint sector run tender-shipment 'findtender:stage:tender' --limit 20
osint sector run automation 'n8n:workflows' --limit 20
osint sector run os-emulators 'qemu:inventory' --limit 20
osint sector run virtual-machines 'libvirt:inventory' --limit 20
osint sector run text-analysis 'google-nlp:This is an example sentence.' --limit 5
osint sector run browser-analysis 'playwright:https://example.org' --limit 10
osint sector run browser-analysis 'cdp:inventory' --limit 10
osint sector run noosint privacy --limit 10
osint sector run datasets 'census:2023/acs/acs5|NAME,B01003_001E|state:*' --limit 10
osint sector run maps-geolocation-transport 'fema:state:TX' --limit 10
osint sector run datasets 'noaa:datasets' --limit 10
osint sector run science 'worldbank:IDN,SP.POP.TOTL,2000,2024' --limit 25
osint sector run nft 'opensea:collection:doodles-official' --limit 1
osint sector run science 'gbif:search:Canis lupus' --limit 10
osint sector run image-analysis /path/to/photo.jpg --limit 1
osint sector run audio 'file:/path/to/audio.flac' --limit 5
osint sector run audio 'acoustid:file:/path/to/audio.flac' --limit 5
osint sector run video 'file:/path/to/video.mp4' --limit 5
osint sector run os-emulators tools:emulators --limit 20
osint sector run virtual-machines tools:virtualization --limit 20
osint sector run files 'archive:/path/to/research.zip' --limit 20
osint sector run text-analysis /path/to/notes.txt --limit 20
osint sector run data-analysis /path/to/research.csv --limit 20
osint sector run browser-analysis 'tls:example.com' --limit 1
osint sector run company-intelligence 'ticker:MSFT' --limit 10
osint sector run company-intelligence 'cik:0000320193' --limit 10
osint sector run iot 'nvd:linux kernel' --limit 10
osint sector run toolkits 'cve:CVE-2024-3094' --limit 1
osint sector run social-media 'mastodon:opensource' --limit 10
osint sector run maps-geolocation-transport 'transit:search:Caltrain' --limit 10
osint sector run maps-geolocation-transport 'transit:onestop:f-9q9-bart' --limit 5
osint sector run maps-geolocation-transport 'transit:near:37.77,-122.42,5000|BART' --limit 10
osint sector run search-engines example.org --limit 10
osint sector run search-engines "https://example.org/research/" --limit 10
osint sector run science "doi:10.1038/s41586-020-2649-2" --limit 1
osint sector run science "openalex:perovskite solar cells" --limit 10
osint sector run datasets "climate observations" --limit 10
osint sector run datasets "hdx:food security" --limit 10
osint sector run tender-shipment "dataset:Kenya" --limit 10
osint sector run tender-shipment "release:68@2024|road" --limit 10
osint sector run advertising-intelligence "public health campaign" --limit 10
osint sector run visualization ./public-dataset.csv
```

The runtime includes WHO AFRO Regional Data Hub aggregate public-health indicators, USAspending.gov federal award metadata, Eurostat aggregate statistics, OECD SDMX aggregate statistics, Macrostrat geological references, GDELT, Common Crawl CDX index search, Transitland public GTFS/GTFS-Realtime/GBFS feed-catalog discovery, Crossref bibliographic search and DOI lookup, OpenAlex scholarly search, Data.gov and Humanitarian Data Exchange CKAN catalog search, OCP Data Registry publication discovery and bounded OCDS release retrieval, Bluesky public search, Matrix public-room directory, GitHub repository search, Openverse, Internet Archive, CISA KEV, OSV, SEC issuer metadata, FDIC, Open Food Facts, Open Prices, CoinGecko, Wikidata, OpenStreetMap Overpass and local file/text/CSV processing. The deeper sector collectors now include USPTO Trademark Decisions and Proceedings (not a general trademark application search), TMDB country-specific watch-provider availability with required JustWatch attribution, Radio Browser station metadata, RDAP plus DNS-over-HTTPS for one public domain/IP, and U.S. Census ACS county-level housing estimates alongside HUD Fair Market Rent. Optional translation requires a user-supplied DeepL key; optional claim review requires a Google Fact Check API key.

Restricted sectors are executable local privacy/defensive utilities: synthetic-sample-only password-strength estimation, identifier/device redaction, supplied-alias duplicate detection, offline phone-format checks, owned-file secret hygiene, and aggregate content-fingerprint analysis. The password estimator requires `sample:` and must never receive a real password. These utilities do not perform private-person lookup, credential-source access, cracking, breach-database searches, subscriber lookup, account attribution, or device tracking.


Optional provider credentials are read from environment variables and are never written into the catalog: `YOUTUBE_API_KEY`, `TMDB_READ_TOKEN`, `META_AD_LIBRARY_TOKEN`, `AOC_META_AD_COUNTRY`, `HUD_USER_API_KEY`, `AOC_HUD_YEAR`, `CENSUS_API_KEY`, `AOC_ACS_YEAR`, `USPTO_ODP_API_KEY`, `AOC_STREAMING_COUNTRY`, `CROSSREF_MAILTO` (or `AOC_CONTACT_EMAIL`, optional polite-pool identification), `TRANSITLAND_API_KEY`, `NVD_API_KEY` (optional higher NVD rate limit), `NOAA_CDO_TOKEN`, `OPENAQ_API_KEY`, `OPENSEA_API_KEY`, `ACOUSTID_CLIENT_KEY`, `ACOUSTID_USER_KEY` (required for AcoustID lookups from 2027-01-01), `AOC_MASTODON_INSTANCE` (default `mastodon.social`), `MASTODON_ACCESS_TOKEN` (optional when the instance requires authenticated public preview), `DEEPL_AUTH_KEY`, and `GOOGLE_FACTCHECK_API_KEY`, `GOOGLE_CLOUD_LANGUAGE_API_KEY`, `N8N_API_KEY` (or `AOC_N8N_API_KEY`), `AOC_N8N_URL` (loopback only), `AOC_TIKA_URL` (loopback only), and `AOC_CDP_URL` (loopback only). Optional local Python packages include DuckDB, PyArrow, Playwright, and Chromium; they require no service credentials. MusicBrainz public search requires a descriptive User-Agent and no more than one request per second. TMDB content is subject to its API terms and attribution requirements; commercial use requires the appropriate agreement. Meta Ad Library results are limited by Meta's regional and ad-category coverage. HUD Fair Market Rent and Census ACS data are U.S. aggregate housing estimates, not individual property listings. Trademark decisions require a separate USPTO ODP key; the adapter covers proceedings/decisions only, not the full Trademark Search or TSDR application-status services. Streaming results are country-specific and must credit JustWatch. Radio Browser returns station metadata, not broadcast schedules or live-stream capture. Common Crawl returns public crawl-index metadata only; underlying page content remains subject to publisher rights and crawl terms. Crossref returns bibliographic metadata and DOI records, not licensed full text; provide `CROSSREF_MAILTO` for polite-pool identification. CKAN search covers Data.gov by default and HDX with the `hdx:` prefix. Open Contracting searches publication metadata by default; `release:ID@YEAR|keyword` downloads and filters a compiled OCDS JSONL release only when the compressed and decompressed payloads fit the 5 MiB processing cap. Domain/IP intelligence performs RDAP and DNS record lookups only; it does not scan ports or probe services. Transitland feed discovery requires an API key and returns bounded feed metadata, public feed URLs, and publisher license/authorization metadata; it does not download GTFS archives or track vehicles. Browser analysis now supports verified TLS certificate inspection for authorized public hosts. Files sector supports local file hashing and ZIP central-directory inspection without extraction. OS emulator and virtual-machine sectors can discover installed local tools without launching them. Text analysis now profiles paragraphs, sentences, lexical diversity, n-grams and contact-pattern counts without returning contact values. Data analysis profiles local CSV schema, column types, missingness, numeric summaries and duplicate rows without returning raw values. Company intelligence supports SEC EDGAR issuer search, ticker resolution and CIK-based recent filing metadata. Image analysis uses local SHA-256/dimension extraction, optional ExifTool metadata and optional OpenCV quality metrics; GPS and identity fields are excluded. Audio supports AcoustID fingerprint matching through optional local fpcalc and ACOUSTID_CLIENT_KEY; only fingerprint and duration are sent. Audio and video sectors support optional ffprobe stream metadata inspection via file:/path/to/media; no content, embedded tags, transcripts or identity data are extracted. NVD supports `nvd:KEYWORDS` and `cve:CVE-ID` selectors through the official API 2.0; GovInfo supports official government publication search; Census and OpenFEMA support aggregate statistics and public disaster declarations; GBIF provides taxonomy search and matching only, with no occurrence coordinates; OpenSea provides collection metadata and aggregate stats only, with wallet/owner lookups excluded; NOAA CDO supports dataset, station and historical-observation selectors; World Bank supports aggregate country indicators; USGS, NWS, Open-Meteo and OpenAQ provide bounded environmental/hazard/weather data routes; it returns defensive CVE metadata only and omits exploit references. Without an API key, NVD's public rate limit applies. Mastodon supports hashtag-only public timeline reads on one configured instance; author identifiers and media URLs are omitted, and some instances require an access token.

This is a functional runtime implementation tranche, not a claim that every upstream provider is ported or Production-approved. Some sector capabilities still share appropriate public-data adapters; further domain-specific adapters remain planned. WHO AFRO and USAspending adapters are implemented but unvalidated; no endpoint checks, tests or CI review were run in this tranche. Runtime tests, endpoint validation, smoke tests and CI review remain deferred as requested.

## Safety and scope

AOC is a source registry and research utility, not an automated private-person search or surveillance suite. It excludes workflows for identifying or tracking private individuals, face recognition, credential discovery, leaked-data lookup, account access, and operational targeting. Domain research is limited to assets you own or are explicitly authorized to assess. Media analysis is limited to files supplied by the user or otherwise authorized media. Historical demographic sources are for aggregate archival research, not locating or profiling people. Respect source terms, privacy, sensitive-data restrictions, rate limits, and applicable law.

## Commands

```sh
# Open-Meteo global historical weather (maximum 31-day window; CC BY 4.0)
osint provider open-meteo historical 1.5 103.8 --start-date 2025-01-01 --end-date 2025-01-07 --timezone Asia/Kuala_Lumpur

# USGS public earthquake events (maximum 366-day window; GeoJSON)
osint provider usgs-earthquake events --start-date 2026-01-01 --end-date 2026-01-31 --min-magnitude 4.5 --limit 100

# World Bank aggregate country indicator (ISO-3 country code)
osint provider world-bank indicator --country IDN --indicator SP.POP.TOTL --start-year 2020 --end-year 2024 --per-page 25
```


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

# NOAA NCEI Climate Data Online v2 (requires NOAA_CDO_TOKEN)
export NOAA_CDO_TOKEN='your-own-token'
osint provider noaa-cdo datasets --limit 25
osint provider noaa-cdo stations --datasetid GHCND --limit 25
osint provider noaa-cdo data --datasetid GHCND --start-date 2025-01-01 --end-date 2025-01-31 --limit 100

# US National Weather Service public API (no API key; US coverage)
osint provider nws forecast 38.8894 -77.0352
osint provider nws forecast 38.8894 -77.0352 --hourly
osint provider nws alerts --area VA

# Live OpenAQ v3 air-quality monitoring locations (requires OPENAQ_API_KEY)
export OPENAQ_API_KEY='your-own-key'
osint provider openaq locations --iso MY --limit 25
# Or search around an explicit WGS84 coordinate pair:
osint provider openaq locations --coordinates 3.75,101.25 --radius 10000 --limit 25
# Fetch original measurements from a sensor ID discovered in a location result:
osint provider openaq measurements 3917 --datetime-from 2026-01-01 --datetime-to 2026-01-31 --limit 1000
```

Search uses deterministic relevance scoring over names, identifiers, categories, descriptions, and access metadata. Results sort by score and then name for stable output. JSON, CSV and readable TXT output can be written to stdout or a local file. Export supports the full catalog or one category. The source registry contains 83 records: 82 executable adapter integrations and one reference-only defensive privacy resource. WHO AFRO and USAspending are included as implemented, unvalidated adapters. The original provider modules remain available. The sector runtime additionally integrates SEC issuer metadata, CISA KEV, OSV, GitHub repositories, OpenAlex, Open Contracting, Data.gov CKAN, CoinGecko, Wayback CDX, GDELT, Openverse, FDIC, Open Food Facts, Google Fact Check, Bluesky, DeepL, Matrix public-room directory, email syntax parsing, Wikidata, OpenStreetMap Overpass, MusicBrainz, YouTube Data API, TMDB, Meta Ad Library and HUD USER Fair Market Rent. OpenAQ requests use the user's own `OPENAQ_API_KEY`; credentials are never stored in the catalog or printed. `osint catalog` remains local metadata search/export; `osint sector run` performs the selected public-source collection or local analysis. NOAA CDO still requires a user-supplied token; NWS is public and covers the United States. Implemented adapters are not Production-approved until separately reviewed; provider-specific quotas, terms and attribution remain applicable.

## Additional directory references and safety

The port also records three discovery references: [Cyber Detective's OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection), [OSINT-Github-profiles](https://github.com/cipher387/OSINT-Github-profiles), and the [Worldwide OSINT tools map](https://cybdetective.com/osintmap/). They are not mirrored wholesale. The GitHub profiles list is retained only as a project-maintainer directory; AOC does not enumerate people or build personal dossiers. The map contains mixed resources, so only reviewed environmental, aggregate statistical, scholarly, and general geospatial sources are added. Personal phonebooks, passenger lists, identity lookups, face search, credential/leak searches, and individual-tracking workflows are excluded.

## Provenance and licensing

The catalog retains upstream repository, commit, license, sync date, and curation-policy metadata in `data/catalog.json`. It is adapted from [Cyber Detective's OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection), licensed under GPL-3.0. The upstream license is preserved at [LICENSES/GPL-3.0.txt](../../LICENSES/GPL-3.0.txt). Names, URLs, descriptions, trademarks, and service terms remain attributable to their respective providers. This is a curated port, not an upstream mirror.

## Development

- Python CLI: `python/aoc`
- Catalog: `data/catalog.json`
- Rust search/export core: `rust-core`
- Provider adapters: `python/aoc/providers` (OpenAQ v3, NOAA NCEI CDO v2, US NWS, USGS Earthquake Catalog, World Bank Indicators API v2 and Open-Meteo Historical Weather API)
- Catalog tests: `tests`
- Project logo: `assets/logo.png`

Create the isolated Python environment from the project root with `python3 -m venv .venv`, then install the editable project and test dependency with `.venv/bin/python -m pip install -e '.[test]'`. Run Python checks with `.venv/bin/python -m pytest tests`; run the CLI with `.venv/bin/python -m aoc.cli ...`. Do not install project/test dependencies into the system interpreter. Run Rust checks with `cargo fmt --check` and `cargo test --locked` from `rust-core`.

## Community standards

See the repository-level [Code of Conduct](../../CODE_OF_CONDUCT.md) for participation expectations and private reporting guidance.

## Alpine package status

Open-Meteo data is licensed under CC BY 4.0; retain the returned attribution when redistributing displayed data. The APKBUILD is a packaging candidate. CI builds for aarch64 and x86_64; no public APK repository or release is created by this branch.


File parsing: Apache Tika is an optional local parser. The `tika:` selector sends user-provided file bytes only to a localhost/loopback Tika server, never a public endpoint. The server must not be exposed to a LAN or the internet because Tika does not provide authentication by default.


DuckDB analytics: install the optional `duckdb` Python package to use `duckdb:/path/to/data.csv`. It profiles one exact local CSV up to 5 MiB in an in-memory database, returns aggregate column statistics only, and does not accept arbitrary SQL or persist a database.


UK procurement: `findtender:feed`, `findtender:stage:tender`, `findtender:updated:FROM|TO[|STAGE]`, `findtender:notice:NNNNNN-YYYY`, and `findtender:ocid:OCID` use the public Find a Tender OCDS release-package API. It is distinct from the authenticated eSender submission API. The adapter returns bounded public procurement summaries and a pagination pointer; respect provider `Retry-After` responses.


Automation: set `N8N_API_KEY` and optionally `AOC_N8N_URL` (default `http://127.0.0.1:5678`) to query your own local n8n instance using `n8n:workflows` or `n8n:executions[:STATUS]`. Only read-only GET metadata is returned. The key is never sent to non-loopback hosts, and workflow mutation/execution is not supported.


Arrow IPC conversion: install the optional PyArrow package and use `arrow:INPUT.csv|OUTPUT.arrow` from either `files` or `data-analysis`. It reads one local CSV up to 5 MiB, caps output dimensions, creates a new `.arrow` file beside the input, and refuses overwrites and symlink targets.


Local virtualization inventory: `qemu:inventory` reports QEMU binary versions and supported machine types without launching a guest. `libvirt:inventory` uses only the local `qemu:///system` connection and returns version, host resource summary and aggregate domain count; guest names and VM lifecycle operations are excluded.


Google Cloud Natural Language: set `GOOGLE_CLOUD_LANGUAGE_API_KEY` to enable `google-nlp:TEXT`. The adapter sends up to 10,000 UTF-8 bytes to Google Cloud and returns sentiment scores only. It does not return sentence text or entities; do not submit personal/sensitive data or use it to score private individuals.


Playwright browser audit: install the optional Playwright Python package and Chromium, then use `playwright:https://PUBLIC_HOST` only for an owned/authorized site. The ephemeral context disables JavaScript, blocks scripts/XHR/fetch, cross-origin traffic, form submissions, POST, downloads, images, media and WebSockets; only page metrics and security headers are returned. No cookies, sessions, credentials or page content are exported.


Local Chrome DevTools Protocol: `cdp:inventory` or `cdp:protocol` queries only `AOC_CDP_URL` (default `http://127.0.0.1:9222`) for browser version/protocol metadata. It never enumerates tabs, opens debugger WebSockets, or reads page content/cookies/storage. Keep the unauthenticated endpoint bound to loopback.


The current provider registry contains 83 source records: 82 executable adapter integrations and one reference-only defensive privacy education source (EFF Surveillance Self-Defense). None is Production-approved. The sector index maps every provider record to its sector and separates implemented adapters from reference-only references. Local Tika, n8n and CDP endpoints are loopback-only; DuckDB and PyArrow operate on local files; Playwright performs constrained static diagnostics only; QEMU/libvirt inventory is read-only.


NASA EONET v3: `eonet:open`, `eonet:closed`, `eonet:all`, `eonet:category:wildfires`, `eonet:open|days=30`, `eonet:categories`, and `eonet:sources` query curated public natural-event metadata. Event geometry is source-reported and may be approximate or stale; this is not an emergency alert or authoritative boundary service.


USGS Water Data OGC API catalogue: use `usgs-water:collections`, `usgs-water:collections:daily`, or `usgs-water:collection:daily` to discover public water-data collection metadata. This adapter intentionally does not query monitoring-site records or observations.


## Environmental event and water-data catalogues

The maps/geolocation/transport runtime exposes two additional read-only public catalogue selectors:

```sh
osint sector run maps-geolocation-transport 'eonet:open|days=30' --limit 20
osint sector run maps-geolocation-transport eonet:categories --limit 20
osint sector run maps-geolocation-transport 'usgs-water:collections:streamflow' --limit 20
osint sector run maps-geolocation-transport usgs-water:collections --limit 20
```

NASA EONET returns curated public natural-event metadata and a bounded sample of source-reported geometries. USGS Water returns OGC API collection metadata only. These selectors do not query monitoring-site observations or infer individual locations. EONET supports `open`, `closed`, `all`, `categories`, `sources`, and `category:CATEGORY_ID`; optional event windows are limited to `days=1..365`. USGS Water supports collection discovery and one validated collection identifier. Both use the shared 1–50 record limit and preserve provider/source provenance.


Macrostrat public geology and stratigraphic reference data are available through these bounded selectors:

```sh
osint sector run science 'macrostrat:columns|interval_name=Permian|lith_type=carbonate' --limit 10
osint sector run science macrostrat:defs:lithologies --limit 10
```

The adapter limits column filters to age, interval, lithology and environment; it does not expose latitude/longitude lookup. Macrostrat data are CC-BY 4.0 and source references should be retained.



## NASA POWER daily solar and meteorological data\n\nUse `osint sector run science 'nasa-power:-6.2,106.8|parameters=T2M,PRECTOTCORR|start=20240101|end=20240131|community=SB' --limit 31` for one coarse coordinate pair. The adapter requires 1-5 explicit parameter IDs, coordinates rounded to at most two decimal places and a maximum 31-day daily interval. It does not expose regional/global bulk harvesting. Follow NASA POWER attribution and avoid excessive repeated requests.\n\n## ONS public dataset catalogue\n\nUse `osint sector run science 'ons:datasets|type=static|offset=0' --limit 20` to list public datasets or `osint sector run science ons:dataset:cpih01 --limit 1` for dataset metadata. The adapter deliberately omits contact details and observation-level personal data. The ONS API is beta and may change; check dataset-specific Open Government Licence notices.\n\n## MET Norway Frost historical weather observations

Frost provides public historical weather and climate station observations. Set the user-owned client ID in `AOC_FROST_CLIENT_ID`; the client secret is not used:

```sh
export AOC_FROST_CLIENT_ID="your-client-id"
osint sector run science 'frost:SN18700|elements=air_temperature|from=2024-01-01T00:00:00Z|to=2024-01-02T00:00:00Z' --limit 50
```

The adapter requires one explicit station, 1-5 element identifiers and a timezone-aware period no wider than 31 days. It sends the client ID through HTTP Basic authentication, never in the URL. Data use is subject to MET Norway terms and NLOD 2.0 / CC BY 4.0 as applicable.

## Bank of Canada economic and financial series

The Bank of Canada Valet API is available for public economic and financial time-series observations:

```sh
osint sector run science 'boc:FXUSDCAD|since=2024-01-01|until=2024-12-31' --limit 100
osint sector run science 'boc:FXUSDCAD,FXEURCAD|recent=30' --limit 30
```

The adapter requires 1-5 explicit series identifiers and either both ISO dates within a maximum five-year window or a recent-observation count from 1 to 1,000. Responses are capped by the shared 5 MiB limit and output record limit. No account, investor or person-level lookup is exposed. The Bank recommends caching, gradual request rates and back-off; its Terms of Use require attribution and prohibit circumventing request limits.

## OECD aggregate statistics

The OECD Data Explorer SDMX API is available through the bounded science adapter:

```sh
# Copy agency, dataflow, version and dimension identifiers from the OECD Data Explorer API query builder.
osint sector run science 'oecd:OECD.SDD.TPS,DSD_PDB@DF_PDB,1.0|AUS+BEL..A|start=2021|end=2024' --limit 10
```

The selector requires an explicit SDMX dataflow and non-empty dimension selections; it rejects the unfiltered `all` selector. Time windows are limited to four calendar years and response bodies use the shared 5 MiB cap. OECD currently limits Data Explorer API downloads to 60 requests per hour, so cache results and avoid repeated requests. API use is subject to OECD Terms and Conditions and dataset-specific notices; preserve dataset attribution. The API returns SDMX-JSON and may change structure when dataflow versions change.


### First non-science sector expansion: Commerce

Commerce now has a bounded Open Prices read adapter in addition to Open Food Facts. It queries one page of up to 50 public product-price records, optionally filtered by currency and a date range no wider than 367 days. Output excludes contributor identifiers/comments, proof data, store IDs, addresses and coordinates. Database reuse follows ODbL attribution/share-alike obligations; image and contributed-content terms are separate. Example: `osint sector run commerce 'prices:Sample Oat Drink|currency=EUR|since=2026-11-01|until=2026-12-01' --limit 20`.

The remaining expansion wave includes Company Intelligence, Banking, Brand/Trademark, Tender, Fact-checking, Social Media and Data Analysis. Their existing source records and adapters are not a claim of exhaustive provider coverage, full subsector research, endpoint validation or Production approval.

## Additional non-science sector adapters

- Archives: `osint sector run archives 'loc:historic maps' --limit 10` uses the Library of Congress JSON API. Public metadata only; item-level media rights remain separate.
- TV/Radio: `osint sector run tv-radio 'tvmaze:planet earth' --limit 10` uses TVmaze's public TV metadata API. Metadata only; no stream or media download.


Company Intelligence expansion: GLEIF public LEI registry lookup is now included alongside SEC EDGAR. It provides bounded legal-entity name search and exact LEI resolution; it does not imply exhaustive company coverage or beneficial-ownership discovery. See `projects/alpine-osint-collection/sectors/public/company-intelligence/README.md`.


Company Intelligence now includes bounded official Companies House UK company search, company-profile and filing-history metadata alongside SEC EDGAR and GLEIF. SEC Company Facts now also supports bounded standardized `us-gaap` concept lookups by CIK, retaining reported units and period metadata. The adapter requires `COMPANIES_HOUSE_API_KEY`, omits address and people-related fields, and remains unvalidated for production pending provider-specific runtime and terms review.


### Trademark-search automation boundaries

AOC only integrates trademark search APIs with an official documented contract and permitted programmatic access. The USPTO Trademark Search website remains a manual browser workflow in this project: its published Terms of Use state that the website databases are not intended for bulk downloads and that unusually high access may be denied whether generated manually or automatically. The existing USPTO Decisions API remains limited to its published proceedings/decisions dataset and is not a general word-mark search endpoint.
