# Shared ingestion contract

All sector modules use the same staged ingestion model while retaining domain-specific schemas.

1. **Discovery:** identify official provider documentation and the exact dataset/API being used.
2. **Provenance:** record provider, dataset identifier, canonical URL, retrieval time, and upstream version when available.
3. **Rights:** capture license URL, attribution, access level, authentication requirements, terms, and retention limits.
4. **Acquisition:** use documented endpoints or downloads only; apply bounded pagination, timeouts, quotas, and explicit authorization for non-public assets.
5. **Normalization:** map source records to the common record envelope without discarding source-specific fields.
6. **Minimization:** omit unnecessary personal fields, redact secrets, and retain only the minimum data required for the stated purpose.
7. **Storage/export:** keep raw data separate from normalized records; make deletion and retention behavior explicit.

## Distribution classes

- `public`: eligible for ordinary review and Production consideration; not automatically approved for execution.
- `restricted`: repository representation only, excluded from Production by default. The restricted modules in this port contain taxonomy and design metadata only.

## Adapter status vocabulary

- `reference-only`: source documentation is indexed, no adapter exists.
- `planned`: provider port is scoped but not implemented.
- `implemented`: an adapter exists in the repository.
- `production-approved`: separately reviewed for package distribution.
- `isolated`: retained in restricted tree and excluded from default Production builds.

## Common requirements

Never treat catalog presence as authorization. Never bypass authentication, paywalls, access controls, rate limits, or provider terms. Use public, aggregate, user-supplied, or explicitly authorized data. Avoid private-person identification, tracking, profiling, credential discovery, leaked/private database lookup, covert surveillance, and operational targeting.
