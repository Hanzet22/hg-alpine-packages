# Bank Information Search

- **Sector ID:** `bank-intelligence`
- **Review class:** `financial-and-privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use official institution-level metadata and aggregate financial indicators only. No private account lookup, account validation, or personal financial profiling.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [Bank of Canada Valet API](https://www.bankofcanada.ca/valet/docs) — Bank of Canada API for global financial time series, including exchange rates, series metadata, groups, and observations.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
