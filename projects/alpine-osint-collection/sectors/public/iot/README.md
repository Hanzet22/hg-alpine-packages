# Internet of Things

- **Sector ID:** `iot`
- **Review class:** `authorization-required`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Only inventory devices on networks the operator owns or is authorized to assess. No internet-wide device targeting or access attempts.

## Upstream subsectors

- public device search engines

## Ingestion contract

- Supported modes: `public-metadata`, `authorized-owned-assets`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [NISTIR 8259A IoT Device Cybersecurity Capability Core Baseline](https://doi.org/10.6028/NIST.IR.8259A) — Owned/authorized IoT device cybersecurity capabilities, including identification, configuration, data protection, access control, updates, and security state awareness; no third-party device discovery or tracking.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
