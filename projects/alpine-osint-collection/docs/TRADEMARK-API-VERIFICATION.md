# Trademark API Verification

Checkpoint: 2026-12-10
Branch: feature/alpine-osint-collection
This checkpoint covers API contracts and one adapter. It does not claim all national offices or all 50 OSINT sectors are complete.

## Decision summary

| Jurisdiction / service | Contract result | Word-mark search | AOC status |
| --- | --- | --- | --- |
| New Zealand — IPONZ v5 | Official POST /trademarksearch contract verified | Yes, Title; type filter includes Word | Reference verified; adapter not yet implemented |
| France — INPI API PI Marques | Official API PI v1.0 verified | Yes, NGram_mark contains and Mark_Exp prefix | Adapter implemented; live auth unvalidated |
| Australia — IP Australia | Official quick-search contract verified | Yes, quickSearchType: WORD | Existing adapter; runtime unvalidated |
| Singapore — IPOS data.gov.sg | Dataset and datastore contract tested | No word-mark query through this dataset API | Exact application-number filter only |
| Thailand — DIP | Dataset catalog, data dictionary and e-Exchange guide reviewed | Not verified | Reference-only |
| Korea — KIPRIS Plus quick-news | Official data.go.kr service description verified | Candidate; mark-name fields exist, exact query parameter not public | Reference-only |
| EUIPO TMview Search | Official regional API product v1.0.0 verified | Exact query fields not inspected | Regional candidate |

## IPONZ — New Zealand

Official portal: https://portal.api.business.govt.nz/api/iponz
Data dictionary: https://portal.api.business.govt.nz/content/IPONZ%20API%20-%20Trade%20Mark%20Search%20data%20dictionary.pdf

Verified:
- POST /trademarksearch in IPONZ API v5.
- Title is case-insensitive, up to 255 characters, with documented wildcard and Boolean search syntax.
- Optional criteria include filing/registration date, status, nature, application type, owner customer ID and agent customer ID.
- Mark type distinguishes Word, Figurative, 3-D, Colour, Sound, Olfactory and Motion.
- Up to 2,000 matching marks per request.
- Access requires approved MBIE API subscription. Use separate sandbox and production keys.

Decision: national word-mark search contract verified; no adapter or subscription approval claimed yet.

## INPI — France

Official technical documentation v1.0 (11 October 2021):
https://www.inpi.fr/sites/default/files/Inpi_doc_tech_API_PI_v1.0_0.pdf
Official access page:
https://data.inpi.fr/content/editorial/apis_pi

Endpoint:
POST https://api-gateway.inpi.fr/services/apidiffusion/api/marques/search

Request fields:
- collections: one or more of FR, EU, WO.
- query: INPI search expression.
- fields: optional response field list.
- position: zero-based offset, 0–500.
- size: 1–200.
- sort: optional field/order; default is descending application date.

Word-mark indexes:
- NGram_mark: contains search, e.g. [NGram_mark=chidat].
- Mark_Exp: prefix search, e.g. [Mark_Exp=archidat*].
- Upstream grammar also supports ET, OU, SAUF, ? and *. AOC constructs a fixed expression around a validated literal and rejects arbitrary query syntax.
- AOC requests only ApplicationNumber, Mark, ClassNumber and MarkCurrentStatusCode, then removes depositor/applicant/representative identity fields.
- Coverage in the v1.0 document: FR marks from 1976 (active and inactive), EU marks in force from 1996, WO marks in force from 1891. INPI states weekly trademark updates.

Authentication:
1. Create/use a DATA INPI account.
2. Request API PI access for Marques.
3. Activate the technical API account.
4. Obtain XSRF cookie, log in, then use access and refresh/session cookies.
5. Configure INPI_API_USERNAME and INPI_API_PASSWORD locally. No credentials are committed.
6. TLS verification remains enabled. The upstream example uses curl -k; AOC does not disable certificate verification.

Runtime selectors:
    osint sector run brand-trademark 'inpi:search:chidat' --limit 10
    osint sector run brand-trademark 'inpi:prefix:archidat' --limit 10

Status: adapter code and mock tests are included; live authentication and response mapping remain unvalidated until an authorized technical account is configured.

## IPOS — Singapore

Official dataset:
https://developers.data.gov.sg/datasets/d_6145acb2130bf781165258e76a584383/view

Dataset ID: d_6145acb2130bf781165258e76a584383
The dataset lists 39 columns and about 885,694 rows at verification time. markData_json is JSON-encoded text. A sampled record contains wordsInMark, descrOfDevice, enTransliteration, enTranslation, chineseCharacter and phoneticEquiv.

Query validation:
- datastore_search with q=ECODERMIE returned HTTP 400: full-text search is unavailable for this dataset.
- Exact filters lookup by applicationNumber returned HTTP 200 and one record.
- filters performs exact top-level field filtering; it does not expose nested markData_json.wordsInMark search.
- The dataset API is not a word-mark search API. The IPOS Digital Hub web page accepts Word(s)-in-mark, but no public machine-readable API contract was verified for that workflow.

Safe bounded exact-application lookup:
    GET https://data.gov.sg/api/action/datastore_search
      ?resource_id=d_6145acb2130bf781165258e76a584383
      &filters={"applicationNumber":"T9708840I"}
      &fields=applicationNumber,filingDate,tradeMarkType,markStatus,markData_json
      &limit=1

Use URL encoding, JSON filters, an applicationNumber allowlist, an output-field allowlist, and a bounded limit. Exclude applicant/proprietor and agent-contact fields. Do not use q or describe this lookup as word-mark search.

## Thailand DIP

Official catalog:
https://catalog.ipthailand.go.th/th/dataset/dip_04060101

Data dictionary:
https://catalog.ipthailand.go.th/dataset/0ea5ac2b-8f6b-4566-a5e6-147c4fd7d1b3/resource/ab68ad9f-709b-4367-8b90-7a69361ffe8d/download/datadict-tm.xlsx

e-Exchange guide:
https://api.ipthailand.go.th/data-exchange/file/DIP-EDW_%E0%B8%84%E0%B8%B9%E0%B9%88%E0%B8%A1%E0%B8%B7%E0%B8%AD%E0%B8%81%E0%B8%B2%E0%B8%A3%E0%B9%83%E0%B8%8A%E0%B9%89%E0%B8%87%E0%B8%B2%E0%B8%99%20API%20Specification.pdf

Verified:
- DIP catalog describes the trademark application dataset as JSON API storage with daily updates.
- Published data dictionary includes application number/date, applicant/agent objects, class/goods/services, status, dates and Mark_Image.
- It does not identify a text word-mark field or documented word-mark query parameter.
- The 16-page e-Exchange manual documents portal registration and token management, not the current trademark-search request body, response schema or word-mark field.
- The previously recorded cloud endpoint and WORH_NAME field were not corroborated by the official materials inspected.

Decision: reference-only. Do not call the previous endpoint or implement a word-mark adapter until DIP supplies the current endpoint contract, query field, response schema, token header and reuse terms.

## KIPRIS Plus — Republic of Korea

Official service listing:
https://www.data.go.kr/data/15065447/openapi.do

The official listing describes a REST/XML trademark application quick-news service with general and field-specific search and Korean/English trademark-name output fields. It covers a subset of domestic applications that passed formal examination, not the complete live register. The listing states up to 1,000 free calls/month; operational access requires review.

The exact upstream request field for searching the mark name is not exposed on the public listing. This is a candidate, not a verified executable word-mark contract. Keep reference-only until the official technical schema is obtained. Authentication keys are per member and must not be shared.

## EUIPO TMview Search — regional candidate

Official API product:
https://dev.euipo.europa.eu/product/tmview-search_100

The official product page lists TMview Search v1.0.0 and limits the current version to information provided by EUIPO and EU national/regional offices. It is regional, not a single national API. Do not infer that the full TMview catalogue of 144 million marks across 81 countries is exposed through this product. The detailed specification is downloadable after API portal sign-in/subscription; exact word-mark query fields remain unverified.

## Current implementation boundaries

- IPONZ: contract verified; no adapter yet.
- INPI: adapter implemented with mock tests; live authentication and response mapping unvalidated.
- IP Australia: existing adapter remains unvalidated.
- IPOS: exact application-number filter validated; word-mark search unsupported by tested dataset API.
- Thailand DIP: reference-only; endpoint and word-mark query contract unverified.
- KIPRIS: candidate; exact mark-name request parameter not verified.
- EUIPO TMview: regional candidate; detailed query schema requires subscription.
- No provider is Production-approved. API access, authentication approval, data rights, response mapping and runtime health are separate gates.
