# Tender and Shipment Information

- **Sector ID:** `tender-shipment`
- **Review class:** `privacy-and-sensitive-location-review`
- **Porting state:** `implemented-unvalidated`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public procurement notices and aggregate logistics statistics. Avoid sensitive live shipment tracking or operational route targeting.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `open-contracting-data`, `find-tender-uk`

## Source references

- [Open Contracting Data Registry](https://data.open-contracting.org/) — Public OCDS datasets and release data.
- [UK Find a Tender OCDS API](https://www.find-tender.service.gov.uk/apidocumentation/1.0/GET-ocdsReleasePackages) — Public UK procurement release packages; no authentication required for the OCDS data API.

## Documentation references

- [U.S. Census Commodity Flow Survey Public Use Microdata: Origin of Shipments](https://www.census.gov/developer/) — Public-use Commodity Flow Survey statistics for aggregate freight analysis; no live shipment, vehicle or person tracking.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Find a Tender selectors: `findtender:feed`, `findtender:stage:tender`, `findtender:updated:2026-12-01T00:00:00|2026-12-09T00:00:00|tender`, `findtender:notice:000001-2021`, or `findtender:ocid:ocds-h6vhtk-0001b4`. Results are bounded OCDS release summaries with a next-page pointer where supplied. Respect `Retry-After` on HTTP 429/503; no automatic retry is performed.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
