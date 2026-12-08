"""Functional sector entry point: advertising-intelligence."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "advertising-intelligence"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
