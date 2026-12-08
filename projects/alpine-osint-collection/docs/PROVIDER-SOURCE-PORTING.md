# Provider Source Porting

This registry separates source discovery from adapter implementation and Production approval. It supplements `data/sector-references.json` (curated references) and `data/sector-documentation.json` (technical/policy documentation).

## Status semantics

- `implemented-existing`: a provider adapter already exists in this repository; this record does not certify current runtime health or Production approval.
- `reference-only`: authoritative provider/API/data documentation has been mapped, but no adapter is claimed.
- `production_status: not-assessed`: authentication, rate limits, licensing, privacy, retention, geographic coverage and operational behavior still require review before release.

## Porting boundaries

Only public, aggregate, environmental, scholarly, government, project-level, user-supplied or explicitly authorized data scopes are represented. Dataset licenses are evaluated per dataset, not inferred from API availability. Credentials must be supplied by the account owner and kept out of source control. No provider is mapped to the seven restricted identity/credential/contact/deception sectors. Do not add private-person lookup, identity resolution, credential or breach discovery, covert tracking, surveillance, or targeting workflows.

## Coverage

The machine-readable registry is `data/provider-porting.json`. Its `sector_coverage` array records sectors with source references; absence of a provider entry means the sector remains taxonomy/documentation-only at this stage. Existing adapters are explicitly distinguished from newly researched references.
