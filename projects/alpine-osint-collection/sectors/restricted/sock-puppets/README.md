# Sock Puppets

- **Sector ID:** `sock-puppets`
- **Review class:** `deception-risk`
- **Porting state:** `ported-scaffold`
- **Distribution:** `restricted`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Restricted taxonomy module only; no deceptive persona creation, impersonation, coordinated inauthentic behavior, or evasion.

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

- [Meta Community Standard: Inauthentic Behavior](https://transparency.meta.com/policies/community-standards/inauthentic-behavior/) — Meta policy prohibiting deceptive inauthentic assets, identity or audience misrepresentation, enforcement evasion, coordinated inauthentic behavior, and misuse of reporting systems; no impersonation tooling or account lookup.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Executable local boundary

Aggregate duplicate content-fingerprint counts by user-supplied time bucket in a local dataset; no persona creation, impersonation or evasion.

This adapter is local-only and does not perform the restricted upstream collection workflow.

## Porting notes

This sector is included under `sectors/restricted/` and excluded from Production by default. Its module preserves taxonomy and defensive documentation without operational private-person, credential, identity, leak-search, or deception workflows.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
