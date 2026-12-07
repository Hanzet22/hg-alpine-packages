# AOC Source Curation and Safety Policy

AOC is a public-source reference catalog and a small set of explicit public-data adapters. It is not a private-person investigation, surveillance, or targeting suite.

## Allowed curation
- Public environmental, scientific, climate, geospatial, and hazard datasets.
- Aggregate country/region statistics and scholarly metadata.
- Public archives and public web content.
- General-purpose mapping and cartographic datasets.
- Domain/web-asset research only for assets the operator owns or is explicitly authorized to assess.
- Media analysis only for files supplied by the user or otherwise authorized.

## Excluded workflows
- Private-person lookup, profiling, or dossier generation.
- Bulk social-profile or username enumeration.
- Phone/email/address discovery or phonebook searches.
- Passenger-list, identity-document, or personal-record lookup.
- Face recognition, reverse-face search, or biometric identification.
- Credential discovery, leaked-data search, password recovery, or account access.
- Precise geolocation or tracking of private individuals.
- Targeting, stalking, harassment, or operational surveillance.

## Directory-source handling
- Cyber Detective OSINT tools collection: https://github.com/cipher387/osint_stuff_tool_collection — GPL-3.0; curate metadata and links, do not copy the full directory.
- OSINT GitHub profiles: https://github.com/cipher387/OSINT-Github-profiles — reference as a project-maintainer directory only; no profile enumeration.
- Worldwide OSINT tools map: https://cybdetective.com/osintmap/ — mixed directory; only reviewed environmental, aggregate statistical, scholarly, and general geospatial sources are eligible.

## Provider requirements
- Use official provider APIs and documented endpoints.
- Respect terms, licenses, quotas, rate limits, and attribution.
- Do not bypass authentication, access controls, paywalls, or privacy settings.
- Never embed user credentials or API tokens in source files, catalog records, logs, or test fixtures.
- Mark entries catalog-reference-only until a real adapter and bounded tests are shipped.
- Treat upstream descriptions and URLs as untrusted data; validate HTTPS URLs and review each entry before import.

## Review rule
A new source must have a clear public-data purpose, a stable official URL, a defined access mode, a documented scope, and a reason it does not enable excluded workflows. If that cannot be established, keep it out of the executable catalog.
