"""Functional sector entry point: image-search."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "image-search"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
