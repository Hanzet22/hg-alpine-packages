# Routine and Data Extraction Automation

- **Sector ID:** `automation`
- **Review class:** `authorization-and-privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `public-metadata`, `authorized-owned-assets`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: none assigned to this sector yet

## Source references

- [n8n API](https://docs.n8n.io/connect/n8n-api/) — Workflow automation on instances owned/administered by the user, using scoped credentials.
- [Playwright](https://playwright.dev/docs/intro) — Browser testing and diagnostics on owned or authorized applications.
- Existing GitHub REST and MDN WebExtensions references remain attached.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [Playwright Python API](https://playwright.dev/python/docs/api/class-page) — Constrained browser rendering and static page diagnostics.

- [n8n API documentation](https://docs.n8n.io/connect/n8n-api/) — Public REST API and authentication reference. The AOC adapter uses read-only endpoints on loopback only.

- [MDN WebExtensions webRequest API](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/webRequest) — WebExtension API for observing, filtering, modifying, redirecting, cancelling, and response-filtering HTTP and WebSocket requests with required permissions.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

Use `osint sector run automation 'playwright:https://example.org' --limit 10` for a site you own or are authorized to assess. This is static, unauthenticated diagnostics only: JavaScript and side-effecting requests are blocked, no browser profile/cookies are used, and page content is not exported.

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

Read-only n8n selectors: `n8n:workflows`, `n8n:executions`, and `n8n:executions:success` (or `error`, `waiting`, `running`, `canceled`, `crashed`, `new`). Set `N8N_API_KEY` and optionally `AOC_N8N_URL` (default `http://127.0.0.1:5678`). The API key is sent only to localhost/loopback. The adapter does not mutate or execute workflows and never retrieves workflow nodes, credentials or execution payloads.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
