# Sector modules

AOC now represents all **50 upstream top-level sectors** as independent modules. Public modules live in `public/`; seven high-risk taxonomy modules live in `restricted/` and are not included in Production by default.

Each module contains `sector.json` and `README.md`. Shared ingestion contracts are in `_shared/`. The porting index is `../data/sector-porting.json`.

**Important distinction:** sector representation is complete at the taxonomy/module layer. Provider-by-provider source imports and live adapters remain a separate implementation layer. No module is silently treated as an executable integration.

- Public modules: 43
- Restricted modules: 7
- Total modules: 50
