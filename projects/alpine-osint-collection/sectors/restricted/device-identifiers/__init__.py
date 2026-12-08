"""Functional sector entry point: device-identifiers."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "device-identifiers"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
