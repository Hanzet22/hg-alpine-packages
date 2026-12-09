# Commerce and Product-Price Intelligence

- **Sector ID:** `commerce`
- **Review class:** `public-commerce-data`
- **Porting state:** `functional-runtime-wired`
- **Distribution:** `public`

## Scope

Commerce research is limited to public product catalogue metadata and publicly contributed product-price records. The runtime does not collect consumer purchase histories, customer identities, seller-account credentials, contributor profiles, or private marketplace data.

## Executable adapters

- **Open Food Facts API:** public packaged-food product, ingredient and label metadata.
- **Open Prices API:** bounded public read-only product-price records. One request and one page of at most 50 results; optional currency and date filters. The adapter strips contributor identifiers/comments, proof records, store IDs, addresses and coordinates.

## Open Prices query

```sh
osint sector run commerce 'prices:Sample Oat Drink|currency=EUR|since=2026-11-01|until=2026-12-01' --limit 20
```

The product name is passed as a provider filter, not interpreted as unrestricted full-text search. The date interval is limited to 367 calendar days. Only one page is fetched per invocation.

## Ingestion and source references

- [Open Food Facts API](https://openfoodfacts.github.io/openfoodfacts-server/api/)
- [Open Prices API guide](https://openfoodfacts.github.io/open-prices/guides/API/)
- [Open Prices production API documentation](https://prices.openfoodfacts.org/api/docs)
- [Amazon Selling Partner API authorization](https://developer-docs.amazon/sp-api/docs/authorizing-selling-partner-api-applications) — seller-authorized access only; not used by the public Open Prices adapter.

Open Prices database reuse is subject to ODbL attribution and share-alike requirements. Product images and contributed content may have separate terms. Provider documentation does not grant reuse rights beyond the stated license and terms.

## Porting notes

This is the first non-science sector deepening tranche. Commerce now has two recorded executable integrations, but neither is Production-approved. Company Intelligence, Banking, Brand/Trademark, Tender, Fact-checking, Social Media and Data Analysis remain in the same planned expansion wave; their existing adapters and source records are not evidence that every provider or subsector has been fully researched.
