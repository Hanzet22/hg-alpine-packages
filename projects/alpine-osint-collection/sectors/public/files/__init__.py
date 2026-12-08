"""Functional sector entry point: files."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "files"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
