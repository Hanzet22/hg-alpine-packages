# Code

- **Sector ID:** `code`
- **Review class:** `standard-review`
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
- Existing AOC adapters: `github-rest`, `osv-api`, `nvd-api`

## Source references

- `github-rest-api`
- `osv-api`
- `spdx-spec`

## Documentation references

- [NIST NVD API 2.0 — Vulnerabilities](https://nvd.nist.gov/developers/vulnerabilities) — Read-only CVE search and defensive vulnerability metadata; no exploit retrieval or execution.

- [Tree-sitter Using Parsers](https://tree-sitter.github.io/tree-sitter/using-parsers/2-basic-parsing.html) — Parse supplied source code into concrete syntax trees for syntax and structural analysis.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. GitHub repository search remains the default. NVD supports nvd:KEYWORDS and cve:CVE-ID selectors; results are defensive CVE metadata only, with no exploit retrieval or execution. Query syntax: `nvd:KEYWORDS` or `cve:CVE-ID`. Optional `NVD_API_KEY` raises the documented API rate limit; unauthenticated access is rate-limited.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
