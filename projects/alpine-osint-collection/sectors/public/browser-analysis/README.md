# Browser Analysis

- **Sector ID:** `browser-analysis`
- **Review class:** `privacy-review`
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
- Existing AOC adapters: `authorized-https-header-inspection`, `verified-tls-certificate-inspection`

## Source references

- [Playwright](https://playwright.dev/docs/intro) — Browser testing and diagnostics on owned or authorized applications.
- [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/) — Debug the user's own browser or authorized test targets.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/) — Local runtime and protocol metadata; target/session APIs are not used.

- [Playwright Python API](https://playwright.dev/python/docs/api/class-page) — Constrained browser rendering and static page diagnostics.

- [Python SSL/TLS Documentation](https://docs.python.org/3/library/ssl.html) — Verified TLS client connections and peer certificate metadata.

- [MDN Performance APIs](https://developer.mozilla.org/en-US/docs/Web/API/Performance_API) — Web APIs for measuring browser and worker performance using performance entries, observers, navigation, resource, paint, event, user-timing, and related metrics.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

Install Playwright and Chromium, then run `osint sector run browser-analysis 'playwright:https://example.org' --limit 10` for a site you own or are authorized to assess. The adapter pins the host to a validated public IPv4 address, disables JavaScript, blocks external origins, scripts, XHR/fetch, forms/POST, downloads, images, media and WebSockets, and exports only page metrics/security headers. It does not use cookies, sessions or logins.

This module is part of the public sector tree. The browser-analysis sector supports HTTPS response-header inspection for owned/authorized hosts, `tls:HOST` verified TLS certificate inspection on port 443, constrained Playwright static diagnostics, and loopback-only CDP metadata inventory. TLS mode rejects non-public DNS resolution, uses the system trust store and returns certificate/protocol metadata only; no port scanning or content scraping. Query syntax: `tls:HOST` or `tls:https://HOST`. The TLS mode performs one verified handshake to port 443 only.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
