# Science

- **Sector ID:** `science`
- **Review class:** `public-research-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `crossref`, `openalex`, `world-bank`

## Source references

- `crossref-rest-api`
- `openalex-api`
- `gbif-api`

## Documentation references

- [GovInfo API Search Service](https://api.govinfo.gov/docs/) — Official government publication metadata search; API key required.

- [GBIF Taxon API v2](https://techdocs.gbif.org/en/openapi/v2/taxon) — Current taxonomic search and matching API; no occurrence locations requested.

- [U.S. Census Bureau Data API User Guide](https://www.census.gov/data/developers/guidance/api-user-guide.html) — Aggregate demographic and economic statistics for public research.

- [World Bank Indicators API v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) — Aggregate country-level development indicators for research.

- [NASA Scientific Information Policy for the Science Mission Directorate (SPD-41a)](https://science.nasa.gov/wp-content/uploads/2023/08/smd-information-policy-spd-41a.pdf) — Scientific data management, FAIR principles, machine-readable/open formats, metadata, repository access, provenance, security, and licensing for NASA SMD-funded data; no person tracking/profiling.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.

## Executable research selectors

- `gbif:search:QUERY` — taxon name search
- `gbif:match:SCIENTIFIC_NAME` — taxonomic name matching

- Bare query — Crossref bibliographic search
- `openalex:QUERY` — OpenAlex scholarly works search
- `doi:10.xxxx/...` — exact Crossref DOI lookup
- `worldbank:ISO3,INDICATOR_CODE,START_YEAR,END_YEAR` — aggregate national indicator series
- `census:DATASET|VARIABLES|FOR[,IN]` — aggregate Census dataset query

World Bank data are country-level aggregates; the adapter does not infer individual attributes or profiles.
