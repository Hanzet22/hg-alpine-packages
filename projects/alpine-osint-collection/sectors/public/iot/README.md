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
- Existing AOC adapters: `cisa-kev`, `nvd-api`

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [NIST NVD API 2.0 — Vulnerabilities](https://nvd.nist.gov/developers/vulnerabilities) — Read-only CVE search and defensive vulnerability metadata; no exploit retrieval or execution.

- [NISTIR 8259A IoT Device Cybersecurity Capability Core Baseline](https://doi.org/10.6028/NIST.IR.8259A) — Owned/authorized IoT device cybersecurity capabilities, including identification, configuration, data protection, access control, updates, and security state awareness; no third-party device discovery or tracking.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. NVD supports nvd:KEYWORDS and cve:CVE-ID selectors for defensive vulnerability awareness. The integration returns CVE descriptions, dates, CVSS metrics and CWE identifiers only; it does not discover devices, scan networks or retrieve exploits. Query syntax: `nvd:KEYWORDS` or `cve:CVE-ID`. Optional `NVD_API_KEY` raises the documented API rate limit; unauthenticated access is rate-limited.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
