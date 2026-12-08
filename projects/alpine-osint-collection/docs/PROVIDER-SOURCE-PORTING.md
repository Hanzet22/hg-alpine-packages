# Provider Source Porting

This registry separates source discovery from adapter implementation and Production approval. It supplements curated sector references and technical/policy documentation.

## Status semantics

- `implemented-existing`: an adapter is present in the repository; runtime health and Production approval are not implied.
- `reference-only`: authoritative provider/API/data documentation is mapped, but no executable adapter is claimed.
- `production_status: not-assessed`: authentication, rate limits, licensing, privacy, retention, geographic coverage and operational behavior still require review.

## Porting boundaries

Only public, aggregate, environmental, scholarly, government, project-level, user-supplied or explicitly authorized data scopes are represented. Credentials must be supplied by the account owner and kept out of source control.

Social-media and messaging references are limited to content explicitly published for public discovery or user-provided exports. Email and file processing is local and user-supplied only. Browser automation and virtualization require ownership or explicit authorization. No private-person lookup, account enumeration, contact harvesting, credential discovery, covert tracking, surveillance, wallet-owner profiling or targeting workflows are included.

Seven restricted identity/credential/contact/deception taxonomy modules remain documented in the source tree and excluded from Production by default. They have no operational provider mappings.

## Current source mapping

The machine-readable registry is `data/provider-porting.json`. At the current branch checkpoint it records **72 source records** across **43 public sectors**: **71 executable adapter integrations** and **one reference-only source**. No provider is Production-approved. The two newest environmental integrations are NASA EONET v3 and USGS Water Data OGC API; both are exposed as bounded, read-only collection/event catalogue selectors through the maps/geolocation/transport runtime. Their outputs are public natural-event metadata or water-data collection metadata, not person-level location records.

## Coverage and maturity

The `sector_coverage` array records mapped source references. Absence of a provider entry means a sector remains taxonomy/documentation-only. Reference-only records are not executable adapters. Executable wiring is not endpoint validation, license approval, or Production readiness. Runtime validation and smoke tests remain separate release gates and must not be inferred from registry counts.
