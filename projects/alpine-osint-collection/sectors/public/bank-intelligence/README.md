# Bank Information Search

- **Sector ID:** `bank-intelligence`
- **Review class:** `financial-and-privacy-review`
- **Porting state:** `functional-runtime-wired`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Public institution-level bank information and aggregate regulatory disclosures only. The module does not look up private customer accounts, validate account numbers, access payment transactions, or profile customers or employees.

## Executable sources

### FDIC BankFind Suite API

Official documentation: [FDIC BankFind API](https://api.fdic.gov/banks/docs/)

The adapter uses the public, read-only BankFind API and supports bounded queries against:

- `institutions`: fuzzy bank-name search and exact FDIC certificate lookup.
- `financials`: quarterly Call Report / Thrift Financial Report indicators.
- `history`: institution structure changes, mergers, name changes and branch events.
- `locations`: current public office/branch directory.
- `deposits`: annual Summary of Deposits at branch level.
- `failures`: public bank failure and assistance records.

Examples:

```bash
osint sector run bank-intelligence "institutions:JPMorgan Chase|state=NY|active=true" --limit 10
osint sector run bank-intelligence "institution:628"
osint sector run bank-intelligence "financials:628" --limit 12
osint sector run bank-intelligence "history:628|code=510"
osint sector run bank-intelligence "locations:628|state=NY" --limit 20
osint sector run bank-intelligence "deposits:628|year=2025"
osint sector run bank-intelligence "failures:all|from=2023-01-01|to=2026-12-31" --limit 20
```

The adapter caps each response at 50 records and 5 MiB, uses a 20-second timeout, projects an explicit field allowlist, and excludes street addresses from branch output. FDIC certificate numbers identify institutions within BankFind; they are not account numbers. Financial amounts and ratios retain the source's units and reporting-period semantics.

### ECB List of Supervised Entities

Official list page: [ECB supervised banks](https://www.bankingsupervision.europa.eu/framework/supervised-banks/html/index.en.html)

The adapter discovers the current XLSX download from the ECB landing page, parses workbook sheets locally, preserves the publication/cut-off date when available, and supports institution-level filtering. It does not hard-code a dated workbook URL.

```bash
osint sector run bank-intelligence "ecb:list" --limit 20
osint sector run bank-intelligence "ecb:search:Deutsche Bank" --limit 10
```

The ECB list distinguishes directly supervised significant institutions from less significant institutions under national-supervisor oversight. Interpret each record against the workbook's cut-off date; the list is not a real-time authorization feed.

### BIS Statistics SDMX API

Official API specification: [BIS SDMX API v2](https://stats.bis.org/api-doc/v2/)

The adapter retrieves SDMX 2.1 structure metadata and aggregate observations from the BIS locational and consolidated banking statistics dataflows.

```bash
osint sector run bank-intelligence "bis:structure:WS_LBS_D_PUB" --limit 20
osint sector run bank-intelligence "bis:data:WS_LBS_D_PUB:*" --limit 20
osint sector run bank-intelligence "bis:data:WS_CBS_PUB:*" --limit 20
```

Only public aggregate statistics are exposed. A BIS observation is not a bank's private balance sheet or a customer/account record. Dimension keys must be interpreted using the corresponding dataflow structure metadata.

## Shared identity and reference sources

- [GLEIF Global LEI Index API](https://www.gleif.org/en/lei-data/gleif-api) — legal-entity identity and LEI registration metadata; shared adapter with Company Intelligence.
- [EBA Pillar 3 Data Hub](https://www.eba.europa.eu/risk-and-data-analysis/pillar-3-data-hub) — public prudential disclosures for covered EEA institutions; reference only in this module.
- [ECB supervised banks list](https://www.bankingsupervision.europa.eu/framework/supervised-banks/html/index.en.html) — executable current XLSX list adapter; cut-off dates are preserved.
- [BIS SDMX API](https://stats.bis.org/api-doc/v2/) — executable SDMX 2.1 adapter for public locational and consolidated aggregate banking statistics.
- [Bank of Canada Valet API](https://www.bankofcanada.ca/valet/docs) — aggregate economic and financial time series; not a bank-account or bank-entity lookup service.

## Data interpretation and limitations

- A fuzzy name match is a candidate, not proof of legal identity. Resolve the FDIC certificate number and cross-check legal names/LEIs where available.
- FDIC BankFind coverage is U.S. FDIC-insured institutions and does not represent every U.S. financial institution or every bank worldwide.
- Call Report amounts are commonly expressed in thousands of U.S. dollars; ratios are percentages. Preserve each dataset's reporting date and field definition before comparing records.
- Branch locations and Summary of Deposits are public institution-level/branch-level datasets. The adapter does not expose private customer records.
- EBA Pillar 3 Data Hub and Bank of Canada Valet remain source references, not executable adapters in this release. ECB and BIS have bounded runtime adapters.
- Public availability does not itself grant unrestricted redistribution rights. Verify the FDIC terms, dataset notices, and each source's current reuse conditions.

## Production status

FDIC, ECB and BIS runtime adapters are implemented but not yet production-approved. CI tests validate parsing, request bounds, source routing and response minimization; they do not certify regulatory completeness, financial advice suitability, or provider uptime.
