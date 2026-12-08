"""Functional sector entry point: browser-analysis."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "browser-analysis"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
