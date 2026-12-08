"""Functional sector entry point: web-capture."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "web-capture"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
