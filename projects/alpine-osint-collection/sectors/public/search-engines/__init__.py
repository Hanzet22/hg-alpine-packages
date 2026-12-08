"""Functional sector entry point: search-engines."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "search-engines"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
