"""Functional sector entry point: archives."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "archives"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
