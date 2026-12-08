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

Every sector is marked `ported-scaffold` when its dedicated module, taxonomy metadata, documentation, and ingestion contract are present. This state does not mean all upstream resources have been imported or that an adapter exists.

## Provider source porting

The provider registry currently records 38 provider/source entries across 31 public sectors: 6 adapters already present in the repository and 32 additional documentation-backed references. The 32 references are not executable adapters. No provider is marked Production-approved; licensing, authentication, quotas, privacy controls, and runtime behavior remain unassessed. New source families include public web archives, news and fact-check indexes, openly licensed media, defensive vulnerability catalogs, public institution and housing statistics, product catalogs, translation and text-analysis services, public social-media data, and advertising transparency records. See `data/provider-porting.json` and the sector-level links in `data/sector-porting.json`.

## Restricted modules

Restricted modules are retained in the source tree for taxonomy completeness and fork-level customization. Their current contents are descriptive schemas and policy boundaries only. They do not include operational private-person search, identity resolution, credential discovery, leaked-data lookup, covert tracking, or deceptive-account workflows. They are excluded from Production by default.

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
