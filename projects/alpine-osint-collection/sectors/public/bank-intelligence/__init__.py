"""Functional sector entry point: bank-intelligence."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "bank-intelligence"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
