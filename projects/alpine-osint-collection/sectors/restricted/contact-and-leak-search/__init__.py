"""Functional sector entry point: contact-and-leak-search."""
from aoc.sector_runtime import run_sector

SECTOR_ID = "contact-and-leak-search"

def run(query: str, limit: int = 20):
    return run_sector(SECTOR_ID, query, limit)
