"""Functional sector entry point: code."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "code"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
