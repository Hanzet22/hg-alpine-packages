"""Functional sector entry point: sock-puppets."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "sock-puppets"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
