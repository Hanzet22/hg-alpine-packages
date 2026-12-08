"""Functional sector entry point: social-media."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "social-media"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
