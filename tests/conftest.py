from pathlib import Path

import pytest

from src.config import load_config
from src.data.models import CompanyData

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


def make_company(**overrides) -> CompanyData:
    """Healthy industrial that passes every Chapter 14 criterion; override any field by keyword."""
    eps = {y: 1.0 for y in range(2011, 2016)}
    eps.update({y: 2.0 for y in range(2016, 2026)})
    fields = dict(
        ticker="TST", name="Test Co", sic=2080, price=24.0, shares_outstanding=1e9,
        eps_diluted=eps, eps_cont_ops_diluted={}, eps_ttm=2.0,
        dividends_by_year={y: 1.0 for y in range(2000, 2026)}, dividend_coverage_start=1999,
        revenue=20e9, equity=40e9, current_assets=30e9, current_liabilities=10e9,
        long_term_debt=5e9, latest_fiscal_year=2025,
    )
    fields.update(overrides)
    return CompanyData(**fields)
