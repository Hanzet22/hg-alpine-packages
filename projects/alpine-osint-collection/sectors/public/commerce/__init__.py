"""Functional sector entry point: commerce."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "commerce"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
