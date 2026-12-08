"""Functional sector entry point: fact-checking."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "fact-checking"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
