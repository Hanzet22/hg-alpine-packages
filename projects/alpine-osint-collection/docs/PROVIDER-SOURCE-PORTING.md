# Provider Source Porting

This registry separates source discovery from adapter implementation and Production approval. It supplements curated sector references and technical/policy documentation.

## Status semantics

- `implemented-existing`: an adapter already exists in this repository; this does not certify runtime health or Production approval.
- `reference-only`: authoritative provider/API/data documentation is mapped, but no adapter is claimed.
- `production_status: not-assessed`: authentication, rate limits, licensing, privacy, retention, geographic coverage and operational behavior still require review.

## Porting boundaries

Only public, aggregate, environmental, scholarly, government, project-level, user-supplied or explicitly authorized data scopes are represented. Credentials must be supplied by the account owner and kept out of source control.

Social-media and messaging references are limited to content explicitly published for public discovery or user-provided exports. Email and file processing is local and user-supplied only. Browser automation and virtualization require ownership or explicit authorization. No private-person lookup, account enumeration, contact harvesting, credential discovery, covert tracking, surveillance, wallet-owner profiling or targeting workflows are included.

Seven restricted identity/credential/contact/deception taxonomy modules remain documented in the source tree and excluded from Production by default. They have no operational provider mappings.

## Current source mapping

The registry now contains **53 source records** across **43 public sectors**: **6 existing adapters** and **47 reference-only sources**. No provider is Production-approved.

The additional source families in this pass cover Matrix public room-directory metadata; email protocol standards; local image and file analysis; privacy self-defense guidance; visualization; authorized workflow and browser automation; NFT catalogue metadata; local SQL and columnar data tooling; OS emulation; and authorized virtualization management.

## Coverage

The machine-readable registry is `data/provider-porting.json`. Its `sector_coverage` array records mapped source references. Absence of a provider entry means a sector remains taxonomy/documentation-only. Reference-only records are not executable adapters.

This pass completes source-reference mapping for all **43 public taxonomy sectors**. It does not implement the 47 reference-only adapters, validate endpoints, approve licenses, run smoke tests, or mark any source Production-ready.
