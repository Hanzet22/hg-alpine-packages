# Databases and Data Analysis

- **Sector ID:** `data-analysis`
- **Review class:** `data-governance-review`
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
- Existing AOC adapters: `local-csv-profiler`

## Source references

- [DuckDB](https://duckdb.org/docs/stable/) — Local SQL analytics over public, aggregate or authorized datasets.
- [Apache Arrow](https://arrow.apache.org/docs/) — Columnar data interchange and processing.
- Existing World Bank and Data.gov public dataset references remain attached.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [Python sqlite3 / DB-API documentation](https://docs.python.org/3/library/sqlite3.html) — Python sqlite3 interface for local SQLite databases, SQL queries, transactions, and DB-API 2.0.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The data-analysis sector performs local CSV profiling on files up to 5 MiB. It returns schema, inferred column types, null/distinct counts, numeric min/max/mean/median/standard deviation, and duplicate-row counts. Raw row values are never returned or uploaded.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
