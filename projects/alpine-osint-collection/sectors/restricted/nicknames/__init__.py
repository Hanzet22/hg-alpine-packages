"""Functional sector entry point: nicknames."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "nicknames"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
