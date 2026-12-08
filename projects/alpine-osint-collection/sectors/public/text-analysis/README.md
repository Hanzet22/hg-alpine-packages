# Text Analysis

- **Sector ID:** `text-analysis`
- **Review class:** `standard-review`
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
- Existing AOC adapters: `local-text-profiler`

## Source references

- No sector-specific provider reference is attached in `data/sector-references.json` yet.

## Documentation references

- [Google Cloud Natural Language analyzeSentiment](https://docs.cloud.google.com/natural-language/docs/reference/rest/v1/documents/analyzeSentiment) — Optional cloud sentiment scores only; text is transmitted to Google Cloud.

- [spaCy API Documentation](https://spacy.io/api/language/) — Local tokenization, linguistic annotations, parsing, entity spans and document categorization on supplied text.

These references describe APIs, standards, formats, libraries, or policies. They do not grant data reuse rights or authorize execution; check provider terms and each dataset's license independently.

## Porting notes

This module is part of the public sector tree. The text-analysis sector processes inline text or a local text file up to 5 MiB. Optional cloud mode: set `GOOGLE_CLOUD_LANGUAGE_API_KEY` and use `google-nlp:TEXT` for sentiment scores only. This sends the text to Google Cloud, so do not submit personal/sensitive data or text about private individuals. The adapter blocks obvious email and private-key patterns, returns no sentence text/entities, and caps each request at 10,000 UTF-8 bytes. It returns counts, lexical diversity, average word length, top terms/bigrams/trigrams and counts of email/URL/phone-like patterns without extracting contact values.

The sector module is a porting unit, not proof that every upstream link or provider has been implemented. See [Full Sector Porting](../../../../docs/FULL-SECTOR-PORTING.md) for the shared architecture and current coverage.
