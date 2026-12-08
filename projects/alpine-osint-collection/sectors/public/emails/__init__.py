"""Functional sector entry point: emails."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "emails"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
