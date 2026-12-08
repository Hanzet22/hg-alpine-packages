"""Functional sector entry point: apps-programs."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "apps-programs"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
