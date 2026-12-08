"""Functional sector entry point: nft."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "nft"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
