"""Functional sector entry point: real-estate."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "real-estate"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
