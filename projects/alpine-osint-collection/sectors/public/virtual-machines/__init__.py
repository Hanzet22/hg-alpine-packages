"""Functional sector entry point: virtual-machines."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "virtual-machines"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
