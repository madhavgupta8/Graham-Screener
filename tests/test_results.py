from src.results import (
    CriterionResult,
    Status,
    check_count,
    check_max,
    check_min,
    fail,
    insufficient,
    na,
    overall_status,
)


def test_check_max_pass_near_fail():
    assert check_max("X", 15.0, 15, 0.10, "≤15").status is Status.PASS
    assert check_max("X", 16.4, 15, 0.10, "≤15").status is Status.NEAR_MISS
    assert check_max("X", 16.6, 15, 0.10, "≤15").status is Status.FAIL
    assert check_max("X", None, 15, 0.10, "≤15").status is Status.INSUFFICIENT_DATA


def test_check_min_near_miss():
    assert check_min("X", 1.85, 2.0, 0.10, "≥2").status is Status.NEAR_MISS
    assert check_min("X", 1.75, 2.0, 0.10, "≥2").status is Status.FAIL


def test_check_count_near_miss_allows_floor_of_tolerance():
    assert check_count("X", 18, 20, 0.10, "20y").status is Status.NEAR_MISS
    assert check_count("X", 17, 20, 0.10, "20y").status is Status.FAIL
    assert check_count("X", 9, 10, 0.10, "10y").status is Status.NEAR_MISS


def test_overall_precedence():
    r = lambda s: CriterionResult("X", s, None, "")
    assert overall_status([r(Status.PASS), r(Status.NA)]) is Status.PASS
    assert overall_status([r(Status.NEAR_MISS), r(Status.INSUFFICIENT_DATA)]) is Status.INSUFFICIENT_DATA
    assert overall_status([r(Status.FAIL), r(Status.INSUFFICIENT_DATA)]) is Status.FAIL


def test_helpers_and_boundaries():
    assert na("X", "why").status is Status.NA
    assert na("X", "why").note == "why"
    i = insufficient("X", "≤15", "no data")
    assert (i.status, i.value, i.threshold) == (Status.INSUFFICIENT_DATA, None, "≤15")
    f = fail("X", -1.0, "≥0", "neg")
    assert (f.status, f.value, f.note) == (Status.FAIL, -1.0, "neg")
    assert check_count("X", 20, 20, 0.10, "20y").value == 20
    assert check_count("X", 9, 10, 0.0, "10y").status is Status.FAIL
    assert check_max("X", 16.5, 15, 0.10, "≤15").status is Status.NEAR_MISS
    assert check_min("X", 1.8, 2.0, 0.10, "≥2").status is Status.NEAR_MISS
    assert overall_status([]) is Status.PASS
    assert overall_status([CriterionResult("X", Status.NA, None, "")]) is Status.PASS
