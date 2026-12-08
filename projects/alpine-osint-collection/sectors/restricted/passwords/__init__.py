"""Functional sector entry point: passwords."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "passwords"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
