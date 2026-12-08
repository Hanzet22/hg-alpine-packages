"""Functional sector entry point: movies."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "movies"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
