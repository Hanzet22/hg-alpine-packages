"""Functional sector entry point: iot."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "iot"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
