"""Writes the answer keys for the test quotes.

The readings, costs and findings below are typed in from the quotes, never copied from the engine's
output, so the tests can catch the engine being wrong.
"""

import json
from pathlib import Path

QUOTES = Path(__file__).parent.parent / "tests" / "quotes"


def v(value=None, evidence=None, **more):
    return {"value": value, "evidence": evidence, **more}


def key(name, *, costs, findings, cancel_by=None, **fields):
    empty = {
        k: v()
        for k in (
            "vendor product seats stated_annual_total start_date term_months auto_renews "
            "renewal_term_months notice_days minimum_seats minimum_annual_spend"
        ).split()
    }
    empty["price_per_seat"] = v(period=None)
    empty["increase"] = {"percent": None, "timing": None, "is_maximum": False, "evidence": None}
    reading = empty | {"one_time_fees": [], "recurring_fees": []} | fields
    out = {"reading": reading, "costs": costs, "cancel_by": cancel_by, "findings": findings}
    (QUOTES / f"{name}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")


def found(kind, level, evidence):
    return {"type": kind, "level": level, "evidence": evidence}


def rise(percent, timing, evidence, is_maximum=False):
    return {
        "percent": percent, "timing": timing, "is_maximum": is_maximum, "evidence": evidence
    }


renews = (
    "The subscription renews automatically for successive twelve (12) month terms unless either "
    "party gives written notice of non-renewal."
)
notice = (
    "Notice of non-renewal must be received at least sixty (60) days before the end of the "
    "current term."
)
up = "Subscription fees increase by 8% on each anniversary of the start date."
fee = "Guided onboarding package: $3,500.00, due once with the first invoice"
line = "Northlane CRM Professional, 40 users at $50.00 per user per month"
key(
    "01-crm",
    vendor=v("Northlane CRM", "NORTHLANE CRM"),
    product=v("Northlane CRM Professional", line),
    seats=v(40, line),
    price_per_seat=v(50, line, period="month"),
    stated_annual_total=v(24000, "Annual subscription: $24,000.00, billed yearly in advance"),
    start_date=v(
        "2027-02-01",
        "The subscription starts on February 1, 2027 and runs for an initial term of twelve (12) "
        "months.",
    ),
    term_months=v(12, "runs for an initial term of twelve (12) months"),
    auto_renews=v(True, renews),
    renewal_term_months=v(12, renews),
    notice_days=v(60, notice),
    increase=rise(8, "every_year", up),
    one_time_fees=[{"name": "Guided onboarding", "amount": 3500, "evidence": fee}],
    costs={"years": [27500, 25920, 27993.60], "three_year": 81413.60},
    cancel_by="2027-12-02",
    findings=[
        found("auto_renewal", "high", renews),
        found("price_increase", "high", up),
        found("notice_window", "medium", notice),
        found("extra_fee", "medium", fee),
    ],
)

least = "Invoices are based on active agents or 25 agents, whichever is greater."
care = (
    "Phone and weekend response is provided under Priority Care at $2,400 per year, which is "
    "required for accounts with more than one location and is invoiced separately."
)
key(
    "02-help-desk",
    vendor=v("Quilldesk", "QUILLDESK"),
    product=v("Quilldesk Team", "Plan: Quilldesk Team"),
    seats=v(18, "Agents: 18"),
    price_per_seat=v(65, "Rate: $65 per agent per month", period="month"),
    stated_annual_total=v(14040, "Yearly total: $14,040"),
    start_date=v("2027-03-01", "Start date: March 1, 2027"),
    term_months=v(24, "Contract length: 24 months, invoiced yearly"),
    auto_renews=v(
        False, "At the end of the contract, service stops unless both sides sign a new order."
    ),
    increase=rise(0, "every_year", "Rates are fixed for 36 months from the start date."),
    minimum_seats=v(25, least),
    recurring_fees=[
        {
            "name": "Priority Care", "amount": 2400, "period": "year",
            "in_stated_total": False, "evidence": care,
        }
    ],
    costs={"years": [21900, 21900, 21900], "three_year": 65700},
    findings=[found("minimum", "high", least), found("extra_fee", "high", care)],
)

more = "This agreement continues for additional 12-month terms at the end of each term."
raise6 = "At each renewal, Paywell may adjust all recurring fees by up to 6%."
move = (
    "Historical data migration is a one-time charge of $1,250.00 and is not part of the annual "
    "total above."
)
key(
    "03-payroll",
    vendor=v("Paywell", "PAYWELL PAYROLL"),
    product=v("Paywell Payroll", "PAYWELL PAYROLL"),
    seats=v(62, "Service Proposal for Tamarack Builders, 62 employees"),
    price_per_seat=v(9, "Per employee: $9.00 per employee per month", period="month"),
    stated_annual_total=v(8136, "Estimated annual total for 62 employees: $8,136.00"),
    start_date=v("2027-04-01", "Service begins April 1, 2027."),
    term_months=v(12, "The first term is 12 months."),
    auto_renews=v(True, more),
    renewal_term_months=v(12, more),
    notice_days=v(30, "You may opt out by telling us in writing 30 days before a term ends."),
    increase=rise(6, "at_renewal", raise6, is_maximum=True),
    one_time_fees=[{"name": "Data migration", "amount": 1250, "evidence": move}],
    recurring_fees=[
        {
            "name": "Base fee", "amount": 120, "period": "month",
            "in_stated_total": True, "evidence": "Base fee: $120.00 per month",
        }
    ],
    costs={"years": [9386, 8624.16, 9141.61], "three_year": 27151.77},
    cancel_by="2028-03-01",
    findings=[
        found("auto_renewal", "high", more),
        found("price_increase", "medium", raise6),
        found("extra_fee", "high", move),
    ],
)

spend = (
    "Customer agrees to a minimum annual spend of $24,000.00, reconciled at the end of each "
    "contract year."
)
rise5 = (
    "On each anniversary of the order start date, all fees and the minimum annual spend rise by 5%."
)
extend = (
    "Following the initial term this order extends for further periods of 24 months each, except "
    "where Customer has declined in writing no fewer than 90 days prior to expiration."
)
seat = "Beamline Editor seat          15    $1,200.00/year    $18,000.00"
key(
    "04-analytics",
    vendor=v("Beamline Analytics, Inc.", "BEAMLINE ANALYTICS, INC."),
    product=v("Beamline Editor", seat),
    seats=v(15, seat),
    price_per_seat=v(1200, seat, period="year"),
    stated_annual_total=v(18000, "Annual total shown above: $18,000.00"),
    start_date=v("2027-01-15", "Order start date: January 15, 2027"),
    term_months=v(36, "Initial term: 36 months"),
    auto_renews=v(True, extend),
    renewal_term_months=v(24, extend),
    notice_days=v(90, extend),
    increase=rise(5, "every_year", rise5),
    minimum_annual_spend=v(24000, spend),
    costs={"years": [24000, 25200, 26460], "three_year": 75660},
    cancel_by="2029-10-16",
    findings=[
        found("auto_renewal", "high", extend),
        found("price_increase", "medium", rise5),
        found("notice_window", "high", extend),
        found("minimum", "high", spend),
    ],
)

cover = "Coverage: 120 devices at $4.00 per device per month"
begin = "Service starts May 1, 2027 for a term of 12 months."
key(
    "05-security",
    vendor=v("Stonegate", "STONEGATE ENDPOINT"),
    product=v("Stonegate Endpoint", "STONEGATE ENDPOINT"),
    seats=v(120, cover),
    price_per_seat=v(4, cover, period="month"),
    stated_annual_total=v(5760, "Annual total: $5,760.00, billed once a year"),
    start_date=v("2027-05-01", begin),
    term_months=v(12, begin),
    auto_renews=v(False, "This quote does not renew on its own."),
    increase=rise(
        0,
        "at_renewal",
        "If you do renew, the price per device stays at $4.00 through April 30, 2030.",
    ),
    costs={"years": [5760, 5760, 5760], "three_year": 17280},
    findings=[],
)

go_on = (
    "Thereafter this Agreement shall continue for consecutive one-year periods, unless a party "
    "delivers written notice of its intent not to continue at least one hundred twenty (120) days "
    "before the then-current period expires."
)
seven = (
    "Cedarline will apply a 7% adjustment to the subscription price at the beginning of each "
    "renewal period."
)
setup = "A one-time implementation fee of $4,800.00 is billed when work begins."
key(
    "06-practice-scheduling",
    vendor=v("Cedarline Software", "CEDARLINE SOFTWARE"),
    product=v("Cedarline Scheduling", "Product: Cedarline Scheduling, Business plan"),
    seats=v(30, "Users: 30"),
    price_per_seat=v(35, "Price: $35.00 per user per month", period="month"),
    stated_annual_total=v(
        12600, "Total annual subscription: $12,600.00, payable in full at signing"
    ),
    start_date=v("2027-06-01", "Subscription start: June 1, 2027"),
    term_months=v(12, "The initial term is one year from the subscription start."),
    auto_renews=v(True, go_on),
    renewal_term_months=v(12, go_on),
    notice_days=v(120, go_on),
    increase=rise(7, "at_renewal", seven),
    one_time_fees=[{"name": "Implementation", "amount": 4800, "evidence": setup}],
    costs={"years": [17400, 13482, 14425.74], "three_year": 45307.74},
    cancel_by="2028-02-01",
    findings=[
        found("auto_renewal", "high", go_on),
        found("price_increase", "high", seven),
        found("notice_window", "high", go_on),
        found("extra_fee", "high", setup),
    ],
)

users = "Backup for 50 users at $6.00 per user per month"
starts = "Service begins on August 1, 2027 and runs for two years."
small = "There is a one-time account setup charge of $150.00."
key(
    "07-practice-backup",
    vendor=v("Juniper Vault", "JUNIPER VAULT"),
    product=v("Juniper Vault", "JUNIPER VAULT"),
    seats=v(50, users),
    price_per_seat=v(6, users, period="month"),
    stated_annual_total=v(3600, "Yearly price: $3,600.00, billed once a year"),
    start_date=v("2027-08-01", starts),
    term_months=v(24, starts),
    auto_renews=v(False, "It does not continue unless you sign a new quote."),
    one_time_fees=[{"name": "Account setup", "amount": 150, "evidence": small}],
    costs={"years": [3750, 3600, 3600], "three_year": 10950},
    findings=[found("extra_fee", "low", small)],
)
