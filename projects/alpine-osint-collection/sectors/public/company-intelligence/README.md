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
- Existing AOC adapters: `sec-edgar`, `gleif-api`, `companies-house-api`

## Source references

- `open-contracting-data`

## Documentation references

- [SEC EDGAR Company Submissions API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) — Public issuer metadata and recent filing history by CIK.

- [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api) — Global Legal Entity Identifier search and legal-entity registration records. Name matching is a candidate match, not identity proof; LEI coverage is not universal.
- [Companies House Public Data API](https://developer-specs.company-information.service.gov.uk/companies-house-public-data-api/reference) — UK registered-company search, company profile and filing-history metadata. Requires an API key using HTTP Basic authentication; the default limit is 600 requests per five-minute window.
- [SEC EDGAR Application Programming Interfaces](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) — SEC APIs for filer submission histories and extracted XBRL company facts, concepts, and reporting frames.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The sector supports issuer name/ticker search, ticker:SYMBOL resolution and cik:CIK lookup through SEC EDGAR, plus GLEIF registered-name search and exact LEI resolution, plus Companies House UK company search, exact company-number lookup and minimized filing-history metadata. GLEIF search syntax: `osint provider gleif search LEGAL_ENTITY_NAME [--country GB] --limit 20`; exact lookup: `osint provider gleif entity 5493001KJTIIGC8Y1R12`. GLEIF results are legal-entity reference data, not proof of identity, full company coverage, beneficial ownership or creditworthiness. CIK lookup returns company-level metadata and a bounded recent filing index; it does not retrieve filing documents or profile private individuals. Query syntax: `ticker:MSFT` or `cik:0000320193`. Standardized XBRL facts are also available using `facts:CIK:US_GAAP_CONCEPT`, for example `osint sector run company-intelligence facts:0000320193:Revenues --limit 10`. The facts adapter reads the SEC Company Facts endpoint once, selects one `us-gaap` concept, retains reported units and period metadata, and returns at most 50 observations per unit. Custom taxonomies and raw filing-document retrieval are not included. The API requires a descriptive User-Agent and must respect SEC fair-access guidance (10 requests/second maximum); AOC performs one request per invocation.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.


Companies House commands (set `COMPANIES_HOUSE_API_KEY` in the environment; never commit the key):

```sh
osint provider companies-house search "Example Holdings" --limit 20
osint provider companies-house company 01234567
osint provider companies-house filings 01234567 --limit 20
```

The Companies House adapter performs one bounded read-only request per invocation, caps each page at 50 records, and deliberately omits registered-office addresses, officers, persons with significant control, personal contact data and free-text filing descriptions. Search matches are candidates, not identity proof. Follow the provider's 600-requests-per-five-minute limit and verify Crown copyright/Open Government Licence applicability and dataset exclusions before redistribution.
