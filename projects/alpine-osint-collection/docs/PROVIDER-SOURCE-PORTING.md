# Provider Source Porting

This registry separates source discovery from adapter implementation and Production approval. It supplements curated sector references and technical/policy documentation.

## Status semantics

- `implemented-existing`: an adapter is present in the repository; runtime health and Production approval are not implied.
- `reference-only`: authoritative provider/API/data documentation is mapped, but no executable adapter is claimed.
- `production_status: not-assessed`: authentication, rate limits, licensing, privacy, retention, geographic coverage and operational behavior still require review.

## Porting boundaries

Only public, aggregate, environmental, scholarly, government, project-level, user-supplied or explicitly authorized data scopes are represented. Credentials must be supplied by the account owner and kept out of source control.

Social-media and messaging references are limited to content explicitly published for public discovery or user-provided exports. Email and file processing is local and user-supplied only. Browser automation and virtualization require ownership or explicit authorization. No private-person lookup, account enumeration, contact harvesting, credential discovery, covert tracking, surveillance, wallet-owner profiling or targeting workflows are included.

Seven restricted identity/credential/contact/deception taxonomy modules remain documented in the source tree and excluded from Production by default. They have no operational provider mappings.

## Current source mapping

The machine-readable registry is `data/provider-porting.json`. At the current branch checkpoint it records **102 source records** across **43 public sectors**: **89 executable adapter integrations** and **13 reference-only sources**. No provider is Production-approved. The two newest environmental integrations are NASA EONET v3 and USGS Water Data OGC API; both are exposed as bounded, read-only collection/event catalogue selectors through the maps/geolocation/transport runtime. Their outputs are public natural-event metadata or water-data collection metadata, not person-level location records.

## Coverage and maturity

The `sector_coverage` array records mapped source references. Absence of a provider entry means a sector remains taxonomy/documentation-only. Reference-only records are not executable adapters. Executable wiring is not endpoint validation, license approval, or Production readiness. Runtime validation and smoke tests remain separate release gates and must not be inferred from registry counts.


## Eurostat Statistics API

The science sector includes a bounded read-only adapter for Eurostat's public Statistics API (JSON-stat 2.0). Examples:

```sh
osint sector run science 'eurostat:demo_r_d3dens|geoLevel=aggregate|last=3' --limit 10
osint sector run science 'eurostat:nama_10_gdp|geo=DE|since=2020|until=2024' --limit 10
```

The default geography is European aggregate data and the default period is the latest five time positions. Explicit geography is limited to a single validated code; `geoLevel` is restricted to `aggregate` or `country`. Time windows require both start and end years and are capped at ten years, or `last=1..10`. Fine-grained NUTS selectors and microdata are not exposed. Responses must be valid JSON-stat datasets and remain subject to the shared 5 MiB response cap. Dataset-specific reuse conditions and source/update metadata must be retained.


## Macrostrat Public Geoscience API

The science sector exposes Macrostrat API v2 for bounded geological-column searches and allowlisted lexicon dictionaries:

```sh
osint sector run science 'macrostrat:columns|interval_name=Permian|lith_type=carbonate' --limit 10
osint sector run science macrostrat:defs:lithologies --limit 10
```

Column filters are restricted to chronostratigraphic interval, age, lithology and environment. Coordinate/location selectors are intentionally unavailable. Returned records are capped at 1-50 and retain Macrostrat's CC-BY 4.0 attribution and source references.


## Trademark API verification

Country-specific API contracts, IPOS query validation, Thailand DIP access limitations and the INPI word-mark adapter are tracked in `docs/TRADEMARK-API-VERIFICATION.md`. Word-mark support is only claimed where the official request contract documents a mark-text search field.


The Swiss IPI Datadelivery API is now a verified national word-mark candidate. Its official trademark XSD exposes WordElement and FeatureCategory=Word; the adapter remains reference-only pending account/terms approval and a live request validation.
