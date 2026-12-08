"""Functional sector entry point: maintainer-projects."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "maintainer-projects"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
