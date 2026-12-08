"""Functional sector entry point: maps-geolocation-transport."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "maps-geolocation-transport"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
