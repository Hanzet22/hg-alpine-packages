# Tools Collections and Toolkits

- **Sector ID:** `toolkits`
- **Review class:** `capability-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- online toolkits
- command-line toolkits

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `osv-api`, `nvd-api`

## Source references

- `spdx-spec`
- `osv-api`

## Documentation references

- [NIST NVD API 2.0 — Vulnerabilities](https://nvd.nist.gov/developers/vulnerabilities) — Read-only CVE search and defensive vulnerability metadata; no exploit retrieval or execution.

- [Sindre Sorhus Awesome collection](https://github.com/sindresorhus/awesome/blob/main/license) — Curated directory of software, tools, and technical resources.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. OSV package lookup remains the default. NVD supports nvd:KEYWORDS and cve:CVE-ID selectors for defensive CVE metadata; no exploit retrieval or execution. Query syntax: `nvd:KEYWORDS` or `cve:CVE-ID`. Optional `NVD_API_KEY` raises the documented API rate limit; unauthenticated access is rate-limited.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
