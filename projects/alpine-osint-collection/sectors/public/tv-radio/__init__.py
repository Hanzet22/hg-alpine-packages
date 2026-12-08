"""Functional sector entry point: tv-radio."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "tv-radio"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
