"""Functional sector entry point: streaming."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "streaming"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
