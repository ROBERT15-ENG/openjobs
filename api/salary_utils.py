"""Salary helpers — KES formatting, monthly vs annual storage."""
from __future__ import annotations

VALID_PERIODS = frozenset({"monthly", "annual"})


def _fmt_amount(n: float, currency: str) -> str:
    return f"{currency} {n:,.0f}"


def annualize(amount: int | float | None, period: str) -> int | None:
    if amount is None:
        return None
    try:
        amount = int(round(float(amount)))
    except (TypeError, ValueError):
        return None
    if period == "monthly":
        return amount * 12
    return amount


def display_amount(stored: int | float | None, period: str) -> int | None:
    """Convert stored (always annual) amount to display units."""
    if stored is None:
        return None
    try:
        stored = int(stored)
    except (TypeError, ValueError):
        return None
    if period == "monthly":
        return max(1, round(stored / 12))
    return stored


def format_salary_range(
    salary_min,
    salary_max,
    currency: str = "AUD",
    period: str = "annual",
) -> str:
    currency = (currency or "AUD").upper()
    period = period if period in VALID_PERIODS else "annual"
    smin = display_amount(salary_min, period)
    smax = display_amount(salary_max, period)
    suffix = " / month" if period == "monthly" and currency == "KES" else ""
    if period == "monthly" and currency != "KES":
        suffix = " / month"
    if period == "annual":
        suffix = " / year"
    if smin and smax:
        if smin == smax:
            return f"{_fmt_amount(smin, currency)}{suffix}"
        return f"{_fmt_amount(smin, currency)} – {_fmt_amount(smax, currency)}{suffix}"
    if smin:
        return f"{_fmt_amount(smin, currency)}+{suffix}"
    if smax:
        return f"Up to {_fmt_amount(smax, currency)}{suffix}"
    return ""