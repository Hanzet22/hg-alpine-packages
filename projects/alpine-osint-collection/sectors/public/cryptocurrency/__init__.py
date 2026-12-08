"""Functional sector entry point: cryptocurrency."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "cryptocurrency"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
