"""Functional sector entry point: noosint."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "noosint"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
