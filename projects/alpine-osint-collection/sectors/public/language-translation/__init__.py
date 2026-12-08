"""Functional sector entry point: language-translation."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "language-translation"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
