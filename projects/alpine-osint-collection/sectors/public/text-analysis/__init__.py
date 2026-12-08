"""Functional sector entry point: text-analysis."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "text-analysis"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
