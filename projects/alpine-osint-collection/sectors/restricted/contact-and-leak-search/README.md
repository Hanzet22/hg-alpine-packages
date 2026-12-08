# Universal Contact Search and Leaks Search

- **Sector ID:** `contact-and-leak-search`
- **Review class:** `prohibited-capability-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `restricted`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Restricted taxonomy module only; no breach/leak search, private-contact discovery, or private database access.

## Upstream subsectors

- No explicit upstream subsector labels; coverage is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `taxonomy-metadata`, `documentation-only`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific source reference is attached yet; this sector is still represented in the porting matrix.

## Porting notes

This sector is included in the repository under `sectors/restricted/` and excluded from Production by default. Its presence preserves taxonomy and extension points; it does not provide private-person, credential, identity, or deception workflows.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
