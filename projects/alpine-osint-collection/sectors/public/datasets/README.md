# Datasets

- **Sector ID:** `datasets`
- **Review class:** `public-data-review`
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
- Existing AOC adapters: `openaq`, `noaa-cdo`, `nws`, `usgs-earthquake`, `world-bank`, `open-meteo`

## Source references

- `data-gov-api`
- `world-bank-api`

## Documentation references

- [GovInfo API Search Service](https://api.govinfo.gov/docs/) — Official government publication metadata search; API key required.

- [GBIF Taxon API v2](https://techdocs.gbif.org/en/openapi/v2/taxon) — Current taxonomic search and matching API; no occurrence locations requested.

- [U.S. Census Bureau Data API User Guide](https://www.census.gov/data/developers/guidance/api-user-guide.html) — Aggregate data query variables and geography predicates.

- [NOAA NCEI Climate Data Online API v2](https://www.ncei.noaa.gov/cdo-web/webservices/v2) — Climate dataset, station and historical observation metadata; requires `NOAA_CDO_TOKEN`.
- [World Bank Indicators API v2](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) — Aggregate country-level development indicators.

- [Dataverse User Guide: Metadata References](https://guides.dataverse.org/en/latest/user/appendix.html) — Standard-compliant dataset metadata and mappings including DDI, DataCite, Dublin Core, ISO 19115, and domain schemas; no personal-data lookup or profiling.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.

## Executable provider selectors

- `govinfo:QUERY` — bounded official U.S. government publication search

- `census:DATASET|VARIABLES|FOR[,IN]` — aggregate Census API query, for example `census:2023/acs/acs5|NAME,B01003_001E|state:*`
- `fema:disasters`, `fema:state:TX`, or `fema:number:1491` — public disaster declaration summaries

- `hdx:QUERY` and `datagov:QUERY` — CKAN dataset catalogs
- `noaa:datasets` — NOAA CDO dataset catalog
- `noaa:stations:DATASET_ID` — stations for one NOAA dataset
- `noaa:data:DATASET_ID|START_DATE|END_DATE` — bounded historical observations
- `worldbank:ISO3,INDICATOR_CODE,START_YEAR,END_YEAR` — country-level indicator series

NOAA requests require `NOAA_CDO_TOKEN`. World Bank requests are public and limited to one indicator, one country code, and a maximum 30-year window. Census uses public aggregate data and an optional `CENSUS_API_KEY`; OpenFEMA requires no API key and follows FEMA rate limits.
