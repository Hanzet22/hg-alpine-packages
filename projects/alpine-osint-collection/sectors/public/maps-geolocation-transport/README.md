# Maps, Geolocation and Transport

- **Sector ID:** `maps-geolocation-transport`
- **Review class:** `sensitive-location-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use coarse/public geographic layers and aggregate transport or hazard datasets. Never derive or expose a private person's precise location, routes, routines, or tactical positioning.

## Upstream subsectors

- social-media-and-photos
- nature
- aviation
- maritime
- railway
- routes
- politics-conflicts-crisis
- worldwide-events
- urban-industrial-infrastructure
- sport-maps
- culture
- street-webcams
- AI-geolocation
- transport
- communications-internet-technologies
- anomalies-lost-places
- street-view
- satellite-aerial-imagery
- other

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `usgs-earthquake`

## Source references

- `geoboundaries-api`
- `openstreetmap-api`
- `natural-earth`

## Documentation references

- [OpenStreetMap Nominatim Usage Policy](https://nominatim.org/release-docs/latest/api/Search/) — Forward geocoding of places, POIs, natural features and transport-related map objects; use aggregate/environmental data only, never people or personal data.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Individual providers still require scope, license, authentication, and implementation review before becoming executable adapters.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
