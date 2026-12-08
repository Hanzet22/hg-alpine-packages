"""Functional sector entry point: domain-ip-links."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "domain-ip-links"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
