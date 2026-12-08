"""Functional sector entry point: trends-news."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "trends-news"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
