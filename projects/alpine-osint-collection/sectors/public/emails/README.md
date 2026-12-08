# Emails

- **Sector ID:** `emails`
- **Review class:** `privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Parse only user-provided mail archives for local organization, redaction, and search. No email address discovery or mailbox access.

## Upstream subsectors

- MBOX files

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- [RFC 5321](https://www.rfc-editor.org/info/rfc5321/) and [RFC 6531](https://www.rfc-editor.org/info/rfc6531/) — SMTP and internationalized email standards for parsing user-provided archives, not address discovery.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [RFC 5322 Internet Message Format](https://www.rfc-editor.org/info/rfc5322/) — Syntax and semantics of Internet message contents, headers, addresses, and message IDs; message-format interoperability only, not contact discovery or address harvesting.
- [RFC 4155 The application/mbox Media Type](https://www.rfc-editor.org/info/rfc4155/) — mbox media type, default format, separators, encoding, interoperability, and security considerations; file-format handling only.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
