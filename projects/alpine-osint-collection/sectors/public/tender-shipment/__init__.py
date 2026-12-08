"""Functional sector entry point: tender-shipment."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "tender-shipment"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
