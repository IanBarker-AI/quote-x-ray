"""The arithmetic. No AI in this file.

We walk through 36 months one at a time, apply each price increase in the month it starts, and
round once per year, to the cent, half up. The three-year cost is the sum of the three rounded years.
"""

from decimal import ROUND_HALF_UP, Decimal

from .schema import Quote

CENT = Decimal("0.01")
PER_YEAR = {"month": 12, "year": 1}


def _d(number: float) -> Decimal:
    return Decimal(str(number))


def _cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, ROUND_HALF_UP)


def yearly_base(q: Quote) -> Decimal | None:
    """Recurring cost for twelve months at the starting price, after any minimums."""
    fees = sum((_d(f.amount) * PER_YEAR[f.period] for f in q.recurring_fees), Decimal(0))
    price, seats = q.price_per_seat, q.seats.value
    if price.value is not None and price.period and seats is not None:
        billed = max(seats, q.minimum_seats.value or 0)
        total = billed * _d(price.value) * PER_YEAR[price.period] + fees
    elif q.stated_annual_total.value is not None:
        outside = [f for f in q.recurring_fees if not f.in_stated_total]
        total = _d(q.stated_annual_total.value)
        total += sum((_d(f.amount) * PER_YEAR[f.period] for f in outside), Decimal(0))
    else:
        return None
    return max(total, _d(q.minimum_annual_spend.value or 0))


def _increases_by(month: int, q: Quote) -> int:
    """How many price increases have happened by this month (month 0 is the first)."""
    if q.increase.timing != "at_renewal":
        return month // 12
    term = q.term_months.value or 12
    if month < term:
        return 0
    return 1 + (month - term) // (q.renewal_term_months.value or term)


def monthly_costs(q: Quote, months: int, *, with_increase: bool = True) -> list[Decimal] | None:
    base = yearly_base(q)
    if base is None:
        return None
    rate = 1 + _d(q.increase.percent or 0) / 100 if with_increase else Decimal(1)
    return [base / 12 * rate ** _increases_by(m, q) for m in range(months)]


def work_out(q: Quote) -> dict:
    """Costs for the report. `missing` says what stopped the math instead of guessing."""
    monthly = monthly_costs(q, 36)
    if monthly is None:
        missing = []
        if q.seats.value is None:
            missing.append("number of seats")
        if q.price_per_seat.value is None or not q.price_per_seat.period:
            missing.append("price per seat")
        return {"missing": missing or ["price"], "years": None, "three_year": None}

    once = sum((_d(f.amount) for f in q.one_time_fees), Decimal(0))
    years = [_cents(sum(monthly[i : i + 12]) + (once if i == 0 else 0)) for i in (0, 12, 24)]
    total = sum(years)

    stated = q.stated_annual_total.value
    if stated is None and q.price_per_seat.value is not None and q.seats.value is not None:
        stated = float(
            q.seats.value * _d(q.price_per_seat.value) * PER_YEAR[q.price_per_seat.period]
        )
    page = _cents(_d(stated)) if stated is not None else None

    notes = []
    if q.increase.percent is None:
        notes.append("The quote does not say what happens to the price later, so we kept it flat.")
    elif q.increase.is_maximum:
        notes.append(f"The increase is “up to” {q.increase.percent:g}%. We used the full amount.")
    if (q.term_months.value or 0) < 36:
        notes.append("Three years assumes you keep the software after the first term.")
    return {
        "missing": [],
        "price_on_page": float(page) if page is not None else None,
        "years": [float(y) for y in years],
        "three_year": float(total),
        "above_page": float(total - 3 * page) if page is not None else None,
        "notes": notes,
    }


def increase_impact(q: Quote) -> float:
    """What price increases add over three years."""
    rising, flat = monthly_costs(q, 36), monthly_costs(q, 36, with_increase=False)
    if rising is None or flat is None:
        return 0.0
    return float(_cents(sum(rising) - sum(flat)))


def minimum_impact(q: Quote) -> float:
    """What minimums add over three years compared with paying for what you asked for."""
    free = q.model_copy(deep=True)
    free.minimum_seats.value = free.minimum_annual_spend.value = None
    with_min, without = monthly_costs(q, 36), monthly_costs(free, 36)
    if with_min is None or without is None:
        return 0.0
    return float(_cents(sum(with_min) - sum(without)))


def renewal_commitment(q: Quote) -> float | None:
    """What one missed cancellation date commits you to."""
    term, more = q.term_months.value, q.renewal_term_months.value
    if not term or not more:
        return None
    monthly = monthly_costs(q, term + more)
    return float(_cents(sum(monthly[term:]))) if monthly else None
