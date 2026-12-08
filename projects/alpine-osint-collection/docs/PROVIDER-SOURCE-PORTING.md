# Provider Source Porting

This registry separates source discovery from adapter implementation and Production approval. It supplements `data/sector-references.json` (curated references) and `data/sector-documentation.json` (technical/policy documentation).

## Status semantics

- `implemented-existing`: a provider adapter already exists in this repository; this record does not certify current runtime health or Production approval.
- `reference-only`: authoritative provider/API/data documentation has been mapped, but no adapter is claimed.
- `production_status: not-assessed`: authentication, rate limits, licensing, privacy, retention, geographic coverage and operational behavior still require review before release.

## Porting boundaries

Only public, aggregate, environmental, scholarly, government, project-level, user-supplied or explicitly authorized data scopes are represented. Dataset licenses are evaluated per dataset, not inferred from API availability. Credentials must be supplied by the account owner and kept out of source control.

The social-media references are restricted to public, platform-exposed content for user-requested topic research and aggregate analysis. They do not authorize account enumeration, relationship mapping, identity resolution, contact extraction or personal profiling. The bank-intelligence source is limited to regulated institutions and aggregate financial data, never customers or account holders. Real-estate sources are limited to public housing statistics, not owners, tenants or residents. Advertising records are for transparency research, not personal ad targeting.

No provider is mapped to the seven restricted identity/credential/contact/deception sectors. Those modules remain in the repository as documentation/taxonomy only and are excluded from Production by default. Do not add private-person lookup, credential or breach discovery, covert tracking, surveillance, or targeting workflows.

## Current source mapping

The registry currently contains **38 source records** across **31 sectors**: **6 existing adapters** and **32 reference-only records**. No provider is Production-approved.

New reference-only source families added in this porting pass:

- **Archives and web capture:** Internet Archive Wayback CDX and Common Crawl URL Index.
- **News and fact-checking:** GDELT DOC 2.0 and Google Fact Check Tools API.
- **Media metadata and discovery:** Openverse and MusicBrainz.
- **Defensive technology:** NIST NVD API 2.0 for vulnerability catalog metadata.
- **Institutional and aggregate data:** FDIC BankFind Suite, HUD USER housing statistics and Open Food Facts product catalog.
- **Social-media public data:** Bluesky Public AppView and Mastodon public timelines, with the privacy boundaries above.
- **Language and text:** DeepL API and Google Cloud Natural Language API.
- **Advertising transparency:** Meta Ad Library API, within its documented eligibility and access scope.

## Coverage

The machine-readable registry is `data/provider-porting.json`. Its `sector_coverage` array records all sectors with mapped source references; absence of a provider entry means the sector remains taxonomy/documentation-only at this stage. Existing adapters are explicitly distinguished from newly researched references.

This pass is source mapping only. It does not implement new adapters, validate endpoint behavior, approve licenses, run smoke tests, or mark any source Production-ready.
