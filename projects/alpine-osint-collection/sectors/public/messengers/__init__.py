"""Functional sector entry point: messengers."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "messengers"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
