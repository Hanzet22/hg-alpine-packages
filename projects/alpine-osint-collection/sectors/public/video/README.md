# Video Editing and Analysis

- **Sector ID:** `video`
- **Review class:** `user-supplied-media`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Use public, aggregate, organization-level, or user-provided data with documented permissions. Preserve attribution, license, provenance, and access constraints; do not expose private-person identity or sensitive personal information.

## Upstream subsectors

- video search engines and tools

## Ingestion contract

- Supported modes: `user-provided-files`, `local-processing`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `youtube-data-api`, `ffprobe-media-metadata` (optional local executable)

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [FFprobe Documentation](https://ffmpeg.org/ffprobe.html) — Local container and stream metadata inspection; AOC excludes embedded tags and identity fields.

- [FFmpeg Documentation](https://www.ffmpeg.org/ffmpeg-filters.html) — Local media conversion, editing, filtering, stream inspection and objective video/audio quality analysis.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. Use `file:/path/to/video-file` for local inspection. If `ffprobe` is installed, the adapter returns technical container, codec, duration, dimension, frame-rate and audio-stream metadata only. It does not inspect frames, extract subtitles, identify people or track individuals. Files remain local and are capped at 5 MiB.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
