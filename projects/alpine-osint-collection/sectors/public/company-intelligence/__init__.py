"""Functional sector entry point: company-intelligence."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "company-intelligence"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
