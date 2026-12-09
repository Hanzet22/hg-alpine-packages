# Brand and Trademark Information

- **Sector ID:** `brand-trademark`
- **Review class:** `public-organization-data`
- **Porting state:** `functional-runtime-wired`
- **Distribution:** `public`
- **Primary source:** WIPO Global Brand Database (manual browser workflow)

## Coverage target

The jurisdiction discovery index includes **all 194 WIPO Member States**. This is a country/office discovery layer, not a claim that 194 national trademark registers are connected, searchable by API, or fully represented in WIPO's Global Brand Database.

For each jurisdiction, the index directs researchers to WIPO's official Directory of Intellectual Property Offices. The national or regional office remains authoritative for territorial rights, local records, filing status and coverage.

## WIPO-first workflow

1. Start with [WIPO Global Brand Database](https://branddb.wipo.int/en/) for Madrid international marks and participating national/regional collections.
2. Check [WIPO GBD Data Coverage](https://branddb.wipo.int/en/coverage) for the exact office collection, record count and coverage period.
3. Use [Madrid Find and Monitor](https://www.wipo.int/en/web/emadrid/find-and-monitor) for international registrations and designated-member status.
4. Verify important results in the relevant [national/regional IP office](https://www.wipo.int/en/web/country-profiles/directory-ip-offices).

**WIPO restriction:** WIPO's FAQ prohibits automated querying and automatic/bulk downloading of the Global Brand Database. AOC does not scrape the GBD, automate search submissions, or bulk-download its records. WIPO integration is a compliant browser launcher plus official coverage/office discovery. National-office APIs are added only after official interface and terms verification.

## CLI

```bash
# WIPO-first manual search launcher; enter the term yourself in the official portal
osint sector run brand-trademark "wipo:search:ACME" --limit 10

# List the 194 WIPO member jurisdictions (maximum 50 rows per response)
osint sector run brand-trademark "wipo:coverage" --limit 50

# Locate a jurisdiction's official IP-office directory entry
osint sector run brand-trademark "country:Indonesia" --limit 10

# Optional USPTO public administrative decisions/proceedings API (API key required)
osint sector run brand-trademark "uspto:decision:likelihood of confusion" --limit 20
```

The USPTO endpoint covers trademark decisions and proceedings; it is not a general trademark application search. Set `USPTO_ODP_API_KEY` to use it.

## Regional systems

The directory also records official discovery portals for the Madrid System, EUIPO, ARIPO, OAPI and BOIP. Regional systems complement national registers; they do not replace territorial verification.

## Data handling

- Preserve source, jurisdiction, collection date, application/registration number, status, Nice class and coverage period when supplied by an official source.
- Absence from a database is not proof that a mark is available.
- Do not present automated similarity results as legal clearance.
- Preserve source terms, attribution and access limits; do not redistribute data where prohibited.
- Use organization/mark-level records only; no private-person profiling or contact harvesting.

## Official references

- [WIPO Global Brand Database](https://www.wipo.int/en/web/global-brand-database/index)
- [WIPO Global Brand Database FAQ](https://www.wipo.int/en/web/global-brand-database/faqs_branddb)
- [WIPO Member States](https://www.wipo.int/en/web/about-wipo/member-states)
- [WIPO Directory of IP Offices](https://www.wipo.int/en/web/country-profiles/directory-ip-offices)
- [USPTO Trademark Decisions and Proceedings API](https://data.uspto.gov/apis/trademark-decisions/search)


## Executable regional connector: EUIPO Trademark Search

The `euipo:search:WORDMARK` selector uses the official EUIPO Trademark Search API (eSearch Plus), which searches the EUIPO database. It is separate from the newly announced TMview API and must not be described as covering all TMview participating offices.

- Production selector: `euipo:search:WORDMARK`
- Sandbox selector: `euipo:sandbox:search:WORDMARK`
- Credentials: `EUIPO_CLIENT_ID` and `EUIPO_CLIENT_SECRET`
- Authentication: OAuth 2.0 client-credentials flow; the API requires an EUIPO account, registered application, approved API subscription and acceptance of terms.
- Search is read-only, bounded to 1–50 records per request, and uses page zero.
- The sandbox and production authentication servers and API hosts are separate.

The TMview API announced on 9 December 2026 is recorded as a separate follow-up target. Its account quota and coverage are not assumed to apply to eSearch Plus. AOC will not claim a TMview connector until its own product contract, API schema and access terms are verified.



## Executable national connector: IP Australia Trade Mark Search

AOC includes a bounded, read-only adapter for IP Australia's official Australian Trade Mark Search API. It uses only the documented quick-search endpoint and does not call the detail endpoint.

- Production selector: \`ipau:search:WORDMARK\`
- Test/sandbox selector: \`ipau:sandbox:search:WORDMARK\`
- Credentials: \`IPAUSTRALIA_CLIENT_ID\` and \`IPAUSTRALIA_CLIENT_SECRET\`
- Authentication: OAuth 2.0 client-credentials flow through IP Australia's External Token API; register an application and request API access through the official developer portal.
- Search: \`POST /search/quick\`, word-mark filter, number-ascending sort.
- The public API description does not publish pagination, response schema, or rate-limit details. The adapter therefore does not invent pagination or claim a validated record mapping; it returns the bounded upstream JSON response and remains \`adapter-implemented-unvalidated\`.
- Test and production hosts and credentials are separate. Do not use sample credentials shown in documentation.

Official references: [IP Australia Trade Mark Search API](https://descriptions.api.gov.au/ipaustralia/trademark-search/iptms.html), [IP Australia API portal](https://portal.api.ipaustralia.gov.au/s/), [IP Australia API access overview](https://www.ipaustralia.gov.au/tools-and-research/professional-resources/apis).


## USPTO Trademark Search access boundary

The USPTO Trademark Search portal is a browser research interface. This project does not automate its undocumented backend or scrape search results. The USPTO Terms of Use state that its online databases are not intended for bulk downloads through website interfaces and that unusually high access volumes, including automated access, may be blocked. Use official, documented APIs such as TSDR for known case identifiers and the separate Trademark Decisions and Proceedings API for its limited proceedings dataset; neither should be mislabeled as a general word-mark search API.

- [USPTO Trademark Search portal](https://tmsearch.uspto.gov/)
- [USPTO website Terms of Use](https://www.uspto.gov/terms-use-uspto-websites)
- [USPTO Trademark bulk data and TSDR API](https://www.uspto.gov/trademarks/apply/check-status-view-documents/trademark-bulk-data)


## Additional national-office API discovery (reference-only)

Two official services are documented but are not full word-mark register search APIs:

- **Canada — CIPO TM Goods and Services Manual API:** searches pre-approved goods/services terminology and Nice classes for drafting applications. It does not search trademark applications or registrations. Public plan requires subscription and documents 25,000 requests/day and 20/minute. AOC records it as reference-only rather than a trademark-register connector. [Official API docs](https://api.ised-isde.canada.ca/en/docs?api=cipo-gsm) · [Terms of Use](https://ised-isde.canada.ca/site/canadian-intellectual-property-office/en/cipo-trademarks-goods-and-services-manual-application-programming-interface-terms-and-conditions-use).
- **Japan — JPO Patent Information Retrieval APIs:** trademark endpoints retrieve status, registration details, documents and related data by known application number or applicant code. The official handbook lists daily limits per endpoint and requires registration, JPO-issued ID/password and bearer access tokens. It does not document a free-text word-mark search endpoint, so AOC keeps it reference-only until a permitted discovery/search interface is established. [Official JPO API site](https://ip-data.jpo.go.jp/) · [English handbook](https://ip-data.jpo.go.jp/files/Handbook_v1.3_e.pdf).

Neither service is counted as an executable trademark word-mark search integration.

## Official national connector candidate: IPONZ New Zealand (reference-only)

The official IPONZ v5 API exposes a genuine national trade mark register search operation, POST /trademarksearch. The official data dictionary documents:

- Title: case-insensitive free-text mark-title search, up to 255 characters; supports *, ?, parentheses, quotation marks, and boolean AND, OR, NOT.
- Filters: filing date, registration date, status, nature, mark type, owner customer ID and agent customer ID.
- Results: up to 2,000 matching marks per request.
- Production endpoint: https://api.business.govt.nz/gateway/intellectual-property-office-nz/v5/trademarksearch
- Sandbox endpoint: https://api.business.govt.nz/sandbox/intellectual-property-office-nz/v5/trademarksearch
- Access: approved MBIE API subscription, RealMe login and possibly a signed MBIE API Access Agreement; use environment-specific Ocp-Apim-Subscription-Key; optional OAuth2 bearer token is documented.

**Implementation status: reference-only.** The public operation page and data dictionary establish the search capability, but the downloadable WSDL/schema and exact SOAPAction/request envelope have not yet been inspected in this environment. AOC deliberately does not guess the SOAP contract or ship a speculative adapter. The 2,000 figure is the maximum result count per request, not a published rate quota. No unrestricted register-data redistribution license is inferred.

Official sources: [IPONZ API overview and WSDL/schema links](https://portal.api.business.govt.nz/api/iponz), [Trade Mark Search data dictionary](https://portal.api.business.govt.nz/content/IPONZ%20API%20-%20Trade%20Mark%20Search%20data%20dictionary.pdf), [IPONZ API access and pricing overview](https://www.iponz.govt.nz/about-iponz/iponz-api/), [MBIE API access agreement and sandbox guidance](https://portal.api.business.govt.nz/getting-started).

## Singapore national application dataset: IPOS / data.gov.sg (reference-only)

The Singapore Government's data.gov.sg portal publishes the IPOS Trade Mark Applications dataset:

- Dataset ID: d_6145acb2130bf781165258e76a584383
- Official datastore endpoint: https://data.gov.sg/api/action/datastore_search
- Observed size at discovery: approximately 885,694 rows, 39 columns; data from January 1939 and daily updates.
- The markData_json column contains mark-level fields including wordsInMark.
- The dataset page states use is free for personal and commercial purposes under the Singapore Open Data Licence. An optional data.gov.sg API key provides higher rate limits and priority support.

**Implementation status: reference-only.** This is a published application dataset, not yet established as a complete live-register search API. Query/filter semantics for targeting markData_json have not been validated, and no rate quota is assumed. The source also contains applicant/proprietor and agent contact/address columns; AOC must exclude those columns and any person-level enrichment from a future adapter. The 3.7 GB bulk CSV is not pulled into AOC.

Official sources: [IPOS Trade Mark Applications dataset](https://developers.data.gov.sg/datasets/d_6145acb2130bf781165258e76a584383/view), [data.gov.sg datastore API sample](https://data.gov.sg/api/action/datastore_search?resource_id=d_6145acb2130bf781165258e76a584383&limit=1).

## Korea: KIPRIS Plus trademark application quick-news API (reference-only)

The Korean Ministry of Intellectual Property's KIPRIS Plus listing on the national data.go.kr portal documents a REST/XML API for Korean trademark applications that have passed formal examination without disqualifying defects.

- Official API listing: https://www.data.go.kr/data/15065447/openapi.do
- Official KIPRIS Plus portal: https://plus.kipris.or.kr/eng/main.do
- Search: general and field-specific search; the listing identifies application number/date, Korean and English trademark name, mark type, classification version and specimen.
- Access: API key required. The official listing states 1,000 free calls per month; development access is auto-approved and operational access requires review approval.
- Scope: application quick-news feed/search, not a complete live national register. Do not claim coverage of all Korean registered marks.
- Terms: KIPRIS Plus membership terms describe per-member authentication keys. Do not share one member's key across unrelated users or expose a shared-key hosted proxy.

**Implementation status: reference-only.** The official listing verifies the API and mark-name fields, but the linked service-specific request URL, exact parameter names and response schema have not yet been independently verified. No speculative endpoint or adapter is added. data.go.kr lists unrestricted permission scope for the API listing; underlying data and KIPRIS Plus service terms still apply.

Official references: [data.go.kr API listing](https://www.data.go.kr/data/15065447/openapi.do), [KIPRIS Plus English portal](https://plus.kipris.or.kr/eng/main.do), [KIPRIS Plus API specification hub](https://plus.kipris.or.kr/portal/main/contents.do?menuNo=210165).

## Thailand: Department of Intellectual Property Trademark Data Exchange (reference-only)

The Thai DIP's official catalog describes a dataset containing all trademark registration applications filed with the department. It includes application/registration metadata, classes, mark representations and status, and is updated daily.

- Official dataset catalog: https://catalog.ipthailand.go.th/th/dataset/dip_04060101
- Official e-Exchange portal: https://exchange.ipthailand.go.th/
- Official API specification: https://api.ipthailand.go.th/data-exchange/file/DIP-EDW_%E0%B8%84%E0%B8%B9%E0%B9%88%E0%B8%A1%E0%B8%B7%E0%B8%AD%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B9%83%E0%B8%8A%E0%B9%89%E0%B8%87%E0%B8%B2%E0%B8%99%20API%20Specification.pdf
- The manual lists a POST trademark data endpoint (tmdata) and body-field inventory including application number, request number, filing date, registration number, WORH_NAME and category.
- Access requires e-Exchange registration and an API token.

**Implementation status: reference-only.** The exact word-mark query semantics, complete request/response schema and token header still need confirmation. The catalog marks the data public and unrestricted for access, but its licence is listed as “other”; redistribution terms are not established. The source includes applicant/agent details and contact fields. Any future AOC adapter must exclude those personal fields and must never embed example tokens from the manual.

## Malaysia: MyIPO IP ONLINE (manual portal reference)

MyIPO's official portal directs users to register for IP ONLINE to search and file patents, trademarks, industrial designs and geographical indications. MyIPO also publishes a Search Trademark page describing text/image search across national and international brand sources.

- [MyIPO Search Trademark](https://www.myipo.gov.my/search-trademark/)
- [IP ONLINE trademark page](https://iponline2u.myipo.gov.my/TM.html)
- Access: account registration for the IP ONLINE workflow.
- Scope: browser-based trademark search; MyIPO's separate search page mentions national and international brand sources, so confirm the collection and source coverage in the portal before treating results as Malaysian-register-only.

**Implementation status: reference-only.** No documented public trademark-search API, developer credentials or reuse licence were verified. AOC does not automate browser requests or scrape hidden endpoints.
