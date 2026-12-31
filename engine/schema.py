"""What we ask the AI to read from a quote. Every value comes with the exact words it came from."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

Period = Literal["month", "year"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Text(Strict):
    value: str | None
    evidence: str | None


class Number(Strict):
    value: float | None
    evidence: str | None


class Whole(Strict):
    value: int | None
    evidence: str | None


class YesNo(Strict):
    value: bool | None
    evidence: str | None


class Rate(Strict):
    """A price, and whether it is charged per month or per year."""

    value: float | None
    period: Period | None
    evidence: str | None


class Increase(Strict):
    percent: float | None
    timing: Literal["every_year", "at_renewal"] | None
    is_maximum: bool
    evidence: str | None


class OneTimeFee(Strict):
    name: str
    amount: float
    evidence: str


class RecurringFee(Strict):
    name: str
    amount: float
    period: Period
    in_stated_total: bool
    evidence: str


class Quote(Strict):
    vendor: Text
    product: Text
    seats: Whole
    price_per_seat: Rate
    stated_annual_total: Number
    start_date: Text
    term_months: Whole
    auto_renews: YesNo
    renewal_term_months: Whole
    notice_days: Whole
    increase: Increase
    minimum_seats: Whole
    minimum_annual_spend: Number
    one_time_fees: list[OneTimeFee]
    recurring_fees: list[RecurringFee]
