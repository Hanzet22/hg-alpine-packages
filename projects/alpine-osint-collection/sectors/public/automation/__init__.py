"""Functional sector entry point: automation."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "automation"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
