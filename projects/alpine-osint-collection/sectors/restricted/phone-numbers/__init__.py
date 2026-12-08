"""Functional sector entry point: phone-numbers."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "phone-numbers"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
