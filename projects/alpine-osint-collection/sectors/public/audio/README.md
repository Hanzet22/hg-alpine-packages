# Sound Identification and Analysis

- **Sector ID:** `audio`
- **Review class:** `user-supplied-media`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- No explicit upstream subsector labels; scope is defined by the sector name and ingestion contract.

## Ingestion contract

- Supported modes: `user-provided-files`, `local-processing`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `musicbrainz-api`, `acoustid-web-service`, `ffprobe-media-metadata` (optional local executable)

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [AcoustID Web Service](https://acoustid.org/webservice) — Match Chromaprint fingerprints to public recording metadata; only fingerprint and duration are sent.

- [FFprobe Documentation](https://ffmpeg.org/ffprobe.html) — Local media container and audio stream metadata inspection; AOC excludes embedded tags and identity fields.

- [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) — Music metadata lookup/search by recording, artist, release, ISRC and related identifiers; non-biometric audio analysis.
- [AcoustID Web Service](https://acoustid.org/chromaprint) — Search supplied audio fingerprints and retrieve linked MusicBrainz recording metadata; near-identical audio matching.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Use `acoustid:file:/path/to/audio-file` for fingerprint matching when `fpcalc` and `ACOUSTID_CLIENT_KEY` are available. The optional `ACOUSTID_USER_KEY` becomes mandatory for lookups from 2027-01-01. Only the fingerprint and duration are transmitted; the audio file is not uploaded. This identifies recordings, not speakers. Use `file:/path/to/audio-file` for local technical inspection. If `ffprobe` is installed, the adapter returns technical format, codec, duration, sample rate and channel data only. It does not extract embedded tags, creator identity, transcripts or voice biometrics. Files remain local and are capped at 5 MiB.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
