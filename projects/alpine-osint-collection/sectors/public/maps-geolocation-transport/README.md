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
- Existing AOC adapters: `usgs-earthquake`, `openstreetmap-overpass`, `transitland-rest-api`, `nws`, `open-meteo`, `openaq`

## Source references

- `geoboundaries-api`
- `openstreetmap-api`
- `natural-earth`

## Documentation references

- [GBIF Taxon API v2](https://techdocs.gbif.org/en/openapi/v2/taxon) — Scientific-name taxonomy search only; no occurrence coordinates.

- [USGS FDSN Event Web Service](https://earthquake.usgs.gov/fdsnws/event/1/) — Public earthquake event catalog.
- [National Weather Service API](https://www.weather.gov/documentation/services-web-api) — Point forecasts and active U.S. weather alerts.
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) — Bounded historical weather series with CC BY 4.0 attribution.
- [OpenAQ API v3](https://docs.openaq.org/) — Public air-quality monitoring locations and sensor measurements.
- [OpenFEMA API](https://www.fema.gov/about/openfema/api) — Public disaster declaration summaries; no survivor or household assistance records.

- [Transitland v2 REST API — Feeds](https://www.transit.land/documentation/rest-api/feeds) — Read-only catalog discovery for GTFS, GTFS-Realtime, GBFS and MDS feeds, including geographic search, stable Onestop IDs, feed URLs, feed versions and publisher-provided license metadata. Requires a Transitland API key.
- [GTFS Schedule Reference](https://gtfs.org/documentation/schedule/reference/) — Static transit feed data model.
- [GTFS Realtime Reference](https://gtfs.org/documentation/realtime/reference/) — Realtime feed schema reference; AOC does not expose live vehicle tracking through this integration.

- [OpenStreetMap Nominatim Usage Policy](https://nominatim.org/release-docs/latest/api/Search/) — Forward geocoding of places, POIs, natural features and transport-related map objects; use aggregate/environmental data only, never people or personal data.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Transitland feed discovery is implemented but unvalidated and requires `TRANSITLAND_API_KEY`. The adapter only returns public feed metadata and publisher-supplied license/authentication information; it does not download GTFS archives or collect vehicle positions. Individual feeds still require license and attribution review before reuse.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.

## Executable query selectors

- `gbif:search:QUERY` or `gbif:match:SCIENTIFIC_NAME` — taxonomy metadata only

- `fema:disasters`, `fema:state:TX`, or `fema:number:1491` — public disaster declaration summaries
- `usgs:START_DATE,END_DATE[,MIN_MAGNITUDE]` — bounded earthquake event search
- `nws:forecast:LAT,LON`, `nws:hourly:LAT,LON`, or `nws:alerts:US_STATE`
- `openmeteo:LAT,LON|START_DATE,END_DATE` — historical weather
- `openaq:locations:ISO2` or `openaq:locations:LAT,LON[,RADIUS_METERS]`
- `openaq:measurements:SENSOR_ID[|DATETIME_FROM|DATETIME_TO]`
- `transit:search:QUERY`, `transit:onestop:ID`, `transit:near:LAT,LON,RADIUS|QUERY`, and `transit:spec:gtfs|QUERY`

Optional credentials: `TRANSITLAND_API_KEY` and `OPENAQ_API_KEY`. All selectors use bounded read-only provider requests; weather and alert results are capped by `--limit`. No individual tracking or private-person location inference is supported.
