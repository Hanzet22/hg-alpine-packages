"""Functional sector entry point: os-emulators."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "os-emulators"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
