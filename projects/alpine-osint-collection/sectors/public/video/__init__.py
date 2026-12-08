"""Functional sector entry point: video."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "video"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
