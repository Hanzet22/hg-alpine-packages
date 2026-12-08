# Social Media

- **Sector ID:** `social-media`
- **Review class:** `privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Limit to public-interest content, aggregate trends, platform-provided public APIs, and user-authorized exports. No bulk profile enumeration, private-account access, or dossier generation.

## Upstream subsectors

- platform-specific public content
- video platforms
- forums and communities
- professional networks
- creator platforms
- gaming communities
- open-source communities

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `bluesky-public-api`, `mastodon-public-api`

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [Bluesky HTTP API Reference](https://bsky.network/docs/api-directory/) — Public-content API reads for non-personal content research; no account correlation, person identification, tracking or profiling.
- [Mastodon Hashtag Timeline API](https://docs.joinmastodon.org/methods/timelines/#tag) — Read-only hashtag timeline for public posts on one configured instance. Some instances require an app token with `read:statuses` scope.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Bluesky search is available through the default social-media adapter. Mastodon is selected with `mastodon:TAG`, uses `AOC_MASTODON_INSTANCE` (default `mastodon.social`), and may require `MASTODON_ACCESS_TOKEN`. The adapter only retains public-visibility hashtag posts and excludes account identifiers and media URLs; it does not support profile or person lookup. Provider terms and post reuse rights still apply.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
