"""Functional sector entry point: image-analysis."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "image-analysis"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
