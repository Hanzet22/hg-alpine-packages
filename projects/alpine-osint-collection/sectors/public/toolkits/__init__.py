"""Functional sector entry point: toolkits."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "toolkits"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
