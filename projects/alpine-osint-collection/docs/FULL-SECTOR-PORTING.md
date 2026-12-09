# Full Sector Porting

## Objective

Represent the complete 50-sector upstream taxonomy in AOC while keeping repository coverage, source ingestion, executable adapters, and Production distribution as separate states.

## Repository layout

- `sectors/public/<sector-id>/`: 43 public/authorized/user-supplied sector modules.
- `sectors/restricted/<sector-id>/`: 7 isolated high-risk sector modules.
- `sectors/_shared/`: common normalized record and provider manifest contracts.
- `data/sector-porting.json`: machine-readable 50-sector index.
- `data/sector-references.json`: reviewed provider documentation references.
- `data/provider-porting.json`: provider-level source registry, sector mappings, access expectations, license notes, and adapter status.
- `data/ingestion-standards.json`: shared metadata/provenance/API/license standards.

## Porting state

The index distinguishes `functional-runtime-wired` for 43 public modules from `restricted-local-runtime-implemented` for 7 isolated modules. All 50 have executable sector entry points, sector metadata, documentation and ingestion contracts. These states do not mean every upstream resource is imported, every provider has a dedicated adapter, or any integration is Production-approved.

## Provider source porting

The provider registry currently records **82 provider/source entries across 43 public sectors**: **81 executable adapter integrations** and **1 reference-only source**. The remaining reference-only source is EFF Surveillance Self-Defense, a defensive privacy education resource rather than an executable API or software adapter. No provider is marked Production-approved. Adapter implementation status is not equivalent to endpoint validation, test coverage, license approval, or production readiness. The registry covers public procurement (including USAspending.gov award metadata), WHO AFRO aggregate health indicators, scholarly and scientific data, open datasets, media catalogs (including Library of Congress archival metadata and TVmaze public television metadata), security advisories, local document/data processing, browser diagnostics, and local virtualization inventory. See `data/provider-porting.json` and the sector-level mappings in `data/sector-porting.json`.

## Restricted modules

Restricted modules are retained in the source tree for taxonomy completeness and provide local-only defensive utilities: synthetic-sample password-strength estimation, identifier redaction, supplied-alias normalization, offline phone-format redaction, owned-file secret hygiene, aggregate content-fingerprint counts, and device-identifier redaction. These utilities do not include private-person search, identity resolution, credential-source access, leaked-data lookup, subscriber discovery, covert tracking, or deceptive-account workflows. They are excluded from Production by default.

## Shared record model

Every future provider adapter should preserve the original provider payload while adding a normalized envelope containing:

- record and sector identifiers;
- provider, dataset identifier, canonical source URL, and source version;
- retrieval timestamp and acquisition method;
- access level, license status, license URL, and attribution;
- data minimization and redaction metadata.

## Provider porting sequence

1. Import a provider's official documentation and machine-readable API description.
2. Record provider scope, terms, authentication, quotas, and data license.
3. Map provider output to the common envelope without losing source-specific fields.
4. Implement a bounded adapter only for public, user-provided, or explicitly authorized data.
5. Keep unreviewed or restricted capabilities isolated and out of default Production.

Testing, endpoint verification, smoke checks, and CI expansion are intentionally scheduled after the current full-sector porting wave, per the active project instruction.

## Sector documentation coverage

The companion `data/sector-documentation.json` maps official API, standard, format, library, and policy references to all 50 top-level sector IDs. Upstream subsection references (such as MBOX and audio fingerprinting) are attached to their parent sector. Restricted sectors receive defensive standards and privacy/policy documentation only; they do not receive operational lookup sources. A documentation reference is not a dataset reuse license, adapter, or authorization.

The research review includes data-ingestion interoperability, open-data quality, and government-catalog interoperability literature: [Sre24], [Vet16], and [Maa10].
