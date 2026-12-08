"""Functional sector entry point: visualization."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "visualization"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
