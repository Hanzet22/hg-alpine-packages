# Messengers

- **Sector ID:** `messengers`
- **Review class:** `privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Support user-provided exports and public channel metadata only where platform terms permit. Never ingest private chats, enumerate contacts, or search private identities.

## Upstream subsectors

- Telegram
- WhatsApp
- WeChat
- Kik
- Slack
- Skype
- Gravatar

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- [Matrix Client-Server API](https://spec.matrix.org/latest/client-server-api/) — Published room-directory metadata only; no user enumeration or private-room/message access.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [Telegram Takeout API](https://core.telegram.org/import-export) — Telegram account and chat data exported through the account holder's selected takeout session.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
