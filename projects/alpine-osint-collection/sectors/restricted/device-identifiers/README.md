# IMEI and Serial Numbers

- **Sector ID:** `device-identifiers`
- **Review class:** `identity-risk`
- **Porting state:** `ported-scaffold`
- **Distribution:** `restricted`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Restricted taxonomy module only; no IMEI/serial lookup, device-owner identification, or device tracking.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `taxonomy-metadata`, `documentation-only`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [Apple User Privacy and Data Use](https://developer.apple.com/app-store/user-privacy-and-data-use/) — Apple privacy guidance covering App Tracking Transparency, advertising identifiers, IDFV limits, tracking definitions, and restrictions on fingerprinting or unique device identification.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Executable local boundary

Local masking and digest-prefix generation for a supplied device identifier; no owner lookup, device attribution or tracking.

This adapter is local-only and does not perform the restricted upstream collection workflow.

## Porting notes

This sector is included under `sectors/restricted/` and excluded from Production by default. Its module preserves taxonomy and defensive documentation without operational private-person, credential, identity, leak-search, or deception workflows.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
