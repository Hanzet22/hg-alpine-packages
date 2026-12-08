"""Functional sector entry point: brand-trademark."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "brand-trademark"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
