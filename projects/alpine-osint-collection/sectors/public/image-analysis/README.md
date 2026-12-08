# Image Analysis

- **Sector ID:** `image-analysis`
- **Review class:** `privacy-review`
- **Porting state:** `ported-scaffold`
- **Distribution:** `public`
- **Upstream taxonomy:** [Cyber Detective OSINT tools collection](https://github.com/cipher387/osint_stuff_tool_collection)

## Scope

Analyze user-supplied or authorized images for non-biometric metadata and editing information. Avoid identifying people or exposing sensitive location metadata.

## Upstream subsectors

- EXIF analysis and editing
- font identification

## Ingestion contract

- Supported modes: `public-api`, `public-download`, `user-provided-data`
- Pipeline: source discovery → provenance and license capture → bounded acquisition → normalization → minimization/redaction → local export.
- Canonical record: [shared record contract](../../_shared/RECORD.schema.json)
- Provider manifest: [provider manifest contract](../../_shared/PROVIDER-MANIFEST.schema.json)
- Existing AOC adapters: `exiftool-metadata` and `opencv-image-processing` (optional local tools)

## Source references

- [OpenCV Image Processing](https://docs.opencv.org/4.x/d7/dbd/group__imgproc.html) — Local, non-identifying image processing for user-supplied images.
- [ExifTool](https://exiftool.org/) — Read/edit metadata in user-provided media; redact sensitive location fields before sharing.

See `data/provider-porting.json` for source scope, authentication, licensing notes and adapter status.

## Documentation references

- [OpenCV Image Processing API](https://docs.opencv.org/4.12.0/d7/dbd/group__imgproc.html) — Local image quality metrics; no identity recognition.

- [ExifTool Documentation](https://exiftool.org/) — Local image metadata extraction; AOC allowlists technical tags and omits sensitive location and identity fields.

- [OpenCV Image Processing API](https://docs.opencv.org/4.12.0/d7/dbd/group__imgproc.html) — Local image processing, geometric transforms, histograms, contours, segmentation and non-identifying computer vision operations.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The `image-analysis` sector accepts a local image file up to 5 MiB. If OpenCV is installed and dimensions are known and within 40 megapixels, it also returns mean luminance, luminance standard deviation and Laplacian variance as technical quality metrics. It does not identify faces or objects. It computes SHA-256 and dimensions; if `exiftool` is installed, it extracts selected format, dimensions, orientation, camera/lens model and software tags. GPS, serial numbers, owner names, comments and file paths are excluded. No image is uploaded and no biometric identification is performed.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
