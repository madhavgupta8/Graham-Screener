"""Criterion result types and threshold comparisons.

Near-miss tolerance follows Graham's waivers (Table 14-3 notes, p. 355;
RULES.md Q11).
"""
import math
from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    PASS = "PASS"
    NEAR_MISS = "NEAR_MISS"
    FAIL = "FAIL"
    NA = "N/A"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    INFO = "INFO"        # MG-5a/5b (RULES 5B): an answer, not a test
    MANUAL = "MANUAL"    # MG-2e, MG-3d, MG-4a..4c (RULES 5B): read the filings yourself


@dataclass(frozen=True)
class CriterionResult:
    rule_id: str
    status: Status
    value: float | None
    threshold: str
    note: str = ""


def check_max(rule_id, value: float | None, limit: float, tol: float,
              threshold: str, note="") -> CriterionResult:
    """Upper-bound test: PASS if value <= limit, NEAR_MISS within limit*(1+tol).

    Near-miss tolerance: Table 14-3 notes, p. 355; RULES.md Q11.
    """
    if value is None:
        return insufficient(rule_id, threshold, note)
    if value <= limit:
        status = Status.PASS
    elif value <= limit * (1 + tol):
        status = Status.NEAR_MISS
    else:
        status = Status.FAIL
    return CriterionResult(rule_id, status, value, threshold, note)


def check_min(rule_id, value: float | None, limit: float, tol: float,
              threshold: str, note="") -> CriterionResult:
    """Lower-bound test: PASS if value >= limit, NEAR_MISS within limit*(1-tol).

    Near-miss tolerance: Table 14-3 notes, p. 355; RULES.md Q11.
    """
    if value is None:
        return insufficient(rule_id, threshold, note)
    if value >= limit:
        status = Status.PASS
    elif value >= limit * (1 - tol):
        status = Status.NEAR_MISS
    else:
        status = Status.FAIL
    return CriterionResult(rule_id, status, value, threshold, note)


def check_count(rule_id, ok: int, required: int, tol: float,
                threshold: str, note="") -> CriterionResult:
    """Count test: PASS if ok >= required; NEAR_MISS if short by at most
    floor(required * tol) years.

    Near-miss tolerance: Table 14-3 notes, p. 355; RULES.md Q11.
    """
    if ok >= required:
        status = Status.PASS
    elif ok >= required - math.floor(required * tol):
        status = Status.NEAR_MISS
    else:
        status = Status.FAIL
    return CriterionResult(rule_id, status, ok, threshold, note)


def na(rule_id, note) -> CriterionResult:
    """Criterion not applicable to this stock (ignored in the overall status)."""
    return CriterionResult(rule_id, Status.NA, None, "", note)


def insufficient(rule_id, threshold, note) -> CriterionResult:
    """Data missing or history too short to evaluate the criterion."""
    return CriterionResult(rule_id, Status.INSUFFICIENT_DATA, None, threshold, note)


def fail(rule_id, value, threshold, note) -> CriterionResult:
    """Unconditional failure, e.g. a non-positive denominator."""
    return CriterionResult(rule_id, Status.FAIL, value, threshold, note)


def overall_status(results: list[CriterionResult]) -> Status:
    """Combine results: FAIL > INSUFFICIENT_DATA > NEAR_MISS > PASS.

    N/A results are ignored; an empty or all-N/A list is PASS.
    """
    present = {r.status for r in results}
    for s in (Status.FAIL, Status.INSUFFICIENT_DATA, Status.NEAR_MISS):
        if s in present:
            return s
    return Status.PASS
