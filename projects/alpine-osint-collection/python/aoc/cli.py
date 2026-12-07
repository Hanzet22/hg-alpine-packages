from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

DEFAULT_CATALOG = Path(__file__).resolve().parents[2] / "data" / "catalog.json"
CATALOG = Path(os.environ.get("AOC_CATALOG", DEFAULT_CATALOG))

def load_catalog() -> dict:
    with CATALOG.open("r", encoding="utf-8") as handle:
        return json.load(handle)

def catalog_list() -> int:
    for category in load_catalog().get("categories", []):
        print(f"{category['id']}\t{category['name']}")
    return 0

def catalog_search(query: str) -> int:
    binary = shutil.which("osint-core")
    if not binary:
        print("osint-core is not installed or not on PATH.", file=sys.stderr)
        return 2
    return subprocess.run([binary, "search", "--catalog", str(CATALOG), "--query", query], check=False).returncode

def main() -> int:
    parser = argparse.ArgumentParser(prog="osint", description="Alpine OSINT Collection")
    sub = parser.add_subparsers(dest="command", required=True)
    catalog = sub.add_parser("catalog", help="Browse the local source catalog")
    catalog_sub = catalog.add_subparsers(dest="catalog_command", required=True)
    catalog_sub.add_parser("list", help="List catalog categories")
    search = catalog_sub.add_parser("search", help="Search catalog metadata")
    search.add_argument("query", help="Search term")
    sub.add_parser("version", help="Show version")
    args = parser.parse_args()
    if args.command == "version":
        from aoc import __version__
        print(f"aoc {__version__}")
        return 0
    if args.catalog_command == "list":
        return catalog_list()
    if args.catalog_command == "search":
        return catalog_search(args.query)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
