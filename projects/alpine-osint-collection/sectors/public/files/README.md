# Files

- **Sector ID:** `files`
- **Review class:** `user-supplied-content`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `user-provided-files`, `local-processing`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `local-file-hash`, `zip-central-directory-inspector`

## Source references

- [Apache Tika](https://tika.apache.org/) — Local file-format detection and text/metadata extraction from user-provided files.
- [ExifTool](https://exiftool.org/) — User-provided media metadata inspection and editing.
- [Apache Arrow](https://arrow.apache.org/docs/) — Columnar data interchange; preserve schema and provenance.
- Existing SPDX and W3C tabular-data references remain attached.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [W3C Model for Tabular Data and Metadata on the Web](https://www.w3.org/TR/tabular-data-model/) — Model and processing guidance for annotated tabular data, including tables, rows, columns, cells, metadata, validation, conversion, and CSV practices.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The files sector computes SHA-256 and MIME metadata for user-supplied files up to 5 MiB. The archive: selector inspects ZIP central-directory names, sizes, compression, encryption flags and path-traversal names without extracting or executing entries. Use `archive:/path/to/file.zip` for ZIP metadata inspection. Output is bounded by `--limit` and the 10,000-entry metadata ceiling.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
