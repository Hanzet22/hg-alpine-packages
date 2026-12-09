# Company Information Search

- **Sector ID:** `company-intelligence`
- **Review class:** `public-organization-data`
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
- Existing AOC adapters: `sec-edgar`, `gleif-api`

## Source references

- `open-contracting-data`

## Documentation references

- [SEC EDGAR Company Submissions API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) — Public issuer metadata and recent filing history by CIK.

- [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api) — Global Legal Entity Identifier search and legal-entity registration records. Name matching is a candidate match, not identity proof; LEI coverage is not universal.
- [SEC EDGAR Application Programming Interfaces](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) — SEC APIs for filer submission histories and extracted XBRL company facts, concepts, and reporting frames.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The sector supports issuer name/ticker search, ticker:SYMBOL resolution and cik:CIK lookup through SEC EDGAR, plus GLEIF registered-name search and exact LEI resolution. GLEIF search syntax: `osint provider gleif search LEGAL_ENTITY_NAME [--country GB] --limit 20`; exact lookup: `osint provider gleif entity 5493001KJTIIGC8Y1R12`. GLEIF results are legal-entity reference data, not proof of identity, full company coverage, beneficial ownership or creditworthiness. CIK lookup returns company-level metadata and a bounded recent filing index; it does not retrieve filing documents or profile private individuals. Query syntax: `ticker:MSFT` or `cik:0000320193`. The API requires a descriptive User-Agent and must respect SEC fair-access guidance (10 requests/second maximum); AOC performs one request per invocation.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
