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

- Supported modes: `public-aggregate-metadata`, `user-authorized-export`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific source reference is attached yet; this sector is still represented in the porting matrix.

## Porting notes

This module is part of the public sector tree. Individual providers still require their own scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
