# Domain, IP and Links

- **Sector ID:** `domain-ip-links`
- **Review class:** `authorization-required`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Security and infrastructure research is restricted to operator-owned or explicitly authorized assets. No indiscriminate scanning, brute force, access-control bypass, or exploit execution.

## Upstream subsectors

- authorized dorks and security research
- APK analysis
- searchers-scrapers-extractors-parsers
- wordlist utilities
- redirect lookup
- cookie analysis
- file metadata and downloads
- backlink analysis
- website analysis
- favicon search
- domain and IP research
- subdomain inventory
- cloud infrastructure
- domain databases
- traffic and technology lookup
- directory discovery
- source analysis
- broken-link checking
- URL unshortening

## Ingestion contract

- Supported modes: `public-metadata`, `authorized-owned-assets`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- `osv-api`
- `github-rest-api`

## Porting notes

This module is part of the public sector tree. Individual providers still require their own scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
