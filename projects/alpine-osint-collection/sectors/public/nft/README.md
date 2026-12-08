# NFT

- **Sector ID:** `nft`
- **Review class:** `financial-and-public-data-review`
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
- Existing AOC adapters: none assigned to this sector yet

## Source references

- [OpenSea API](https://docs.opensea.io/reference) — Public collection, token and marketplace catalogue metadata only; no wallet-owner profiling.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [OpenSea API v2 Overview](https://docs.opensea.io/reference/api-overview) — Collection metadata and aggregate market statistics; API key required.

- [ERC-721 Non-Fungible Token Standard](https://eips.ethereum.org/EIPS/eip-721) — Ethereum smart-contract interface for NFT ownership, transfers, approvals, receiver handling, and optional metadata and enumeration extensions.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Query syntax: `opensea:collection:SLUG` or `opensea:stats:SLUG`. Set `OPENSEA_API_KEY`; the adapter returns collection-level public metadata and aggregate volume/floor statistics only. It does not query wallets, owners or holders.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
