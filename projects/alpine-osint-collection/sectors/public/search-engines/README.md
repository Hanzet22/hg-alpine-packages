# Search Engines

- **Sector ID:** `search-engines`
- **Review class:** `source-and-content-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use ordinary public web search and public directories for lawful research. Exclude darknet/leak searching, exposed credential discovery, and private-record lookup.

## Upstream subsectors

- open directories
- universal search
- darknet and deep-web search
- public bucket discovery
- authorized bug-bounty and vulnerability search
- file-sharing search
- DuckDuckGo tools
- Google tools

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [Brave Search API Documentation](https://api-dashboard.search.brave.com/api-reference/web/search/get) — Web, news, image, video and place search results from Brave's index.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
