# Alpine OSINT Collection — Code of Conduct and Use Policy

This policy ships with Alpine OSINT Collection (AOC). It governs project participation and the default use boundaries of the packaged collection. It is not a substitute for provider terms, applicable law, or a maintainer's review of a specific integration.

## Community conduct

Contributors and users participating in AOC project spaces must be respectful, constructive, and evidence-led. Critique code and proposals rather than people. Respect privacy, consent, licenses, attribution, provider terms, and rate limits. Do not harass, threaten, stalk, intimidate, discriminate against, or retaliate against another participant.

Do not publish private or identifying information without permission. Do not pressure contributors to disclose personal information, credentials, private communications, or access tokens. Report suspected violations privately to the repository owner or a maintainer; do not place sensitive incident details in public issues.

## Default package policy

AOC is a multi-sector public-source research collection. Its catalog may describe a broad range of sectors, but catalog presence does not authorize an activity and does not mean an integration is executable.

The package defaults to:
- public, aggregate, non-sensitive datasets and documented public APIs;
- user-supplied or otherwise authorized files and media;
- domains, networks, and web assets owned by the operator or explicitly authorized for assessment;
- local analysis that does not disclose data to a third party unless the operator explicitly chooses a documented provider;
- read-only provider access, bounded requests, conservative timeouts, and provider rate-limit compliance;
- explicit disclosure of authentication, network use, data destination, attribution, and license requirements.

The package must not provide turnkey workflows for doxxing, stalking, private-person tracking or profiling, identity inference, face recognition or face-search, private contact discovery, credential theft or validation, leaked/private database lookup, account compromise, covert surveillance, or operational targeting. Sensitive location and transport records must not be used to identify or track private individuals. Security testing integrations must be limited to assets the operator owns or is explicitly authorized to assess.

## Sector classification

Every sector and catalog record must carry a review classification. Sectors may be visible in the taxonomy while their entries remain reference-only, disabled, or excluded. A sector's inclusion never overrides the package policy.

Required record states:
- `reference-only`: documentation/link only; no AOC execution path.
- `review-required`: awaiting source, license, privacy, and capability review.
- `implemented`: a bounded adapter exists, has tests, and satisfies the package policy.
- `disabled`: retained for taxonomy/provenance but unavailable to execution.

High-risk or ambiguous sources must remain `review-required`, `reference-only`, or `disabled` until reviewed. No integration may silently enable a prohibited workflow.

## Data handling

Do not store API keys, passwords, session cookies, or private user data in the catalog, logs, test fixtures, or source control. Secrets must be supplied at runtime through the user's environment or a secure secret store. Avoid logging request headers, credentials, personal records, or full sensitive payloads. Prefer data minimization, bounded retrieval, local processing, and explicit output paths.

## Enforcement

Maintainers may reject, disable, or remove contributions that violate this policy or provider terms. Enforcement should be proportionate, documented where safe, and applied consistently. Maintainers are also bound by this policy. Retaliation against reporters or witnesses is prohibited.

## Scope and precedence

This policy applies to the AOC source tree, packaged defaults, documentation, issues, pull requests, releases, and official project spaces. Where this policy conflicts with a provider's stricter terms or applicable law, the stricter requirement applies. AOC does not grant authorization to access any third-party system or data.

## Reporting

Report policy or security concerns privately to the repository owner or a maintainer through a contact method published on the maintainer's GitHub profile. Do not disclose exploitable details or private data in a public issue. For immediate danger, use appropriate local emergency channels rather than relying on repository moderation.
