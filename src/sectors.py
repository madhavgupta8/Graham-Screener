"""Sector classification by SIC code (Q12, RULES.md)."""
from enum import StrEnum


class Sector(StrEnum):
    INDUSTRIAL = "industrial"
    UTILITY = "utility"
    FINANCIAL = "financial"


def _in_ranges(sic: int | None, ranges) -> bool:
    return sic is not None and any(lo <= sic <= hi for lo, hi in ranges)


def classify_sector(sic: int | None, cfg: dict) -> Sector:
    """Q12, sector table: utility, then financial, else industrial.

    Railroads map to INDUSTRIAL (Q12b); an unknown SIC maps to INDUSTRIAL.
    """
    if _in_ranges(sic, cfg["sectors"]["utility"]):
        return Sector.UTILITY
    if _in_ranges(sic, cfg["sectors"]["financial"]):
        return Sector.FINANCIAL
    return Sector.INDUSTRIAL


def is_railroad(sic: int | None, cfg: dict) -> bool:
    """Q12b, p. 362 note only: True if the SIC is in the railroad ranges."""
    return _in_ranges(sic, cfg["sectors"]["railroad"])
