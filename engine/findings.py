"""The five things worth pushing back on. Rules, not AI."""

import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from . import costs, rules
from .schema import Quote

ORDER = {"high": 0, "medium": 1, "low": 2}


def _money(amount: float) -> str:
    return f"${Decimal(str(amount)).quantize(Decimal(1), ROUND_HALF_UP):,}"


def cancel_by(q: Quote) -> date | None:
    """Last safe day to say no: the last day of the first term, minus the notice window."""
    if not (q.start_date.value and q.term_months.value and q.notice_days.value):
        return None
    try:
        start = date.fromisoformat(q.start_date.value)
    except ValueError:
        return None
    months = start.month - 1 + q.term_months.value
    year, month = start.year + months // 12, months % 12 + 1
    renews = date(year, month, min(start.day, calendar.monthrange(year, month)[1]))
    return renews - timedelta(days=1 + q.notice_days.value)


def find(q: Quote) -> list[dict]:
    found = []

    def add(kind, title, meaning, ask, level, evidence, impact=None, impact_label=None):
        found.append(
            {
                "type": kind,
                "title": title,
                "meaning": meaning,
                "ask": ask,
                "level": level,
                "impact": round(impact, 2) if impact else None,
                "impact_label": impact_label if impact else None,
                "evidence": evidence,
            }
        )

    if q.auto_renews.value:
        months = q.renewal_term_months.value or q.term_months.value or 12
        add(
            "auto_renewal",
            "Renews by itself",
            f"If you forget to cancel, you are signed up for another {months} months.",
            "Can we make renewal opt-in, so it only continues if we both sign again?",
            rules.level(months, rules.AUTO_RENEWAL),
            q.auto_renews.evidence,
            costs.renewal_commitment(q),
            "locked in if you miss the date",
        )

    if q.increase.percent:
        up_to = "up to " if q.increase.is_maximum else ""
        when = "at each renewal" if q.increase.timing == "at_renewal" else "every year"
        add(
            "price_increase",
            "Price goes up",
            f"Your price can rise {up_to}{q.increase.percent:g}% {when}."
            if up_to
            else f"Your price rises {q.increase.percent:g}% {when}.",
            f"The quote allows a price increase of {up_to}{q.increase.percent:g}% {when}. "
            "Can we lock today's price for three years?",
            rules.level(q.increase.percent, rules.PRICE_INCREASE),
            q.increase.evidence,
            costs.increase_impact(q),
            "added over three years",
        )

    # A notice window only bites when the deal renews by itself.
    days = q.notice_days.value or 0
    if q.auto_renews.value and days > rules.NOTICE_OK_UP_TO:
        last_day = cancel_by(q)
        by = f" Say no by {last_day:%B} {last_day.day}, {last_day.year}." if last_day else ""
        add(
            "notice_window",
            "Early cancellation deadline",
            f"You must cancel {days} days before the term ends.{by}",
            f"Can we shorten the {days}-day cancellation notice to 30 days?",
            rules.level(days, rules.NOTICE_DAYS),
            q.notice_days.evidence,
        )

    seats, floor = q.seats.value or 0, q.minimum_seats.value or 0
    base = costs.yearly_base(q) or 0
    spend = q.minimum_annual_spend.value or 0
    asked_for = costs.yearly_base(costs.without_minimums(q)) or 0
    seat_text = (
        f"You cannot drop below {floor} seats."
        if floor <= seats
        else f"You need {seats} seats but pay for at least {floor}."
    )
    seat_ask = f"Can we remove the {floor}-seat minimum and pay for the seats we use?"
    spend_text = f"You owe at least {_money(spend)} a year."
    spend_ask = f"Can we remove the {_money(spend)} yearly minimum and pay for what we use?"
    for amount, now, name, text, ask in (
        (floor, seats, "minimum_seats", seat_text, seat_ask),
        (spend, asked_for, "minimum_annual_spend", spend_text, spend_ask),
    ):
        if not amount:
            continue
        near = now and amount / float(now) * 100 >= rules.MINIMUM_CLOSE
        extra = costs.minimum_impact(q, name)
        add(
            "minimum",
            "Minimum you must pay",
            text,
            ask,
            "high" if extra else "medium" if near else "low",
            getattr(q, name).evidence,
            extra,
            "extra over three years",
        )

    year = q.stated_annual_total.value or float(base) or 1
    for fee in [*q.one_time_fees, *(f for f in q.recurring_fees if not f.in_stated_total)]:
        yearly = fee.amount * costs.PER_YEAR[fee.period] if hasattr(fee, "period") else None
        amount = yearly or fee.amount
        if not amount:
            continue
        add(
            "extra_fee",
            "Fee outside the price",
            f"{fee.name}: {_money(amount)}{' a year' if yearly else ' once'}, "
            "on top of the yearly price.",
            f"Can you include this in the price: {fee.name}, {_money(amount)} a year?"
            if yearly
            else f"Can you waive or reduce this one-time charge: {fee.name}, {_money(amount)}?",
            rules.level(amount / year * 100, rules.EXTRA_FEES),
            fee.evidence,
            amount * 3 if yearly else amount,
            "over three years" if yearly else "in year one",
        )

    return sorted(found, key=lambda f: (ORDER[f["level"]], -(f["impact"] or 0)))
