# Universal Contact Search and Leaks Search

- **Sector ID:** `contact-and-leak-search`
- **Review class:** `prohibited-capability-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `restricted`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Restricted taxonomy module only; no breach/leak search, private-contact discovery, or private database access.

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

- [EU General Data Protection Regulation (Regulation (EU) 2016/679)](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679) — Rules and principles for personal-data processing, including lawfulness, purpose limitation, minimization, storage limitation, security, and data-subject rights; does not authorize contact discovery, breach searching, identity resolution, or profiling.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Executable local boundary

Local pattern scan of one user-owned file for private-key/token-like material; reports line numbers and pattern categories only, with no breach/leak source access.

This adapter is local-only and does not perform the restricted upstream collection workflow.

## Porting notes

This sector is included under `sectors/restricted/` and excluded from Production by default. Its module preserves taxonomy and defensive documentation without operational private-person, credential, identity, leak-search, or deception workflows.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
