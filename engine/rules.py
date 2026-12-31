"""The bar for high, medium and low. Edit the numbers here; nothing else needs to change.

Each list reads: at or above this number, use this level. The first match wins.
"""

# Months you are locked in for if it renews by itself
AUTO_RENEWAL = [(12, "high"), (3, "medium"), (0, "low")]

# Yearly price increase, in percent
PRICE_INCREASE = [(7, "high"), (4, "medium"), (0, "low")]

# Days of notice you must give. 30 days or fewer is normal and is not flagged.
NOTICE_OK_UP_TO = 30
NOTICE_DAYS = [(90, "high"), (45, "medium"), (0, "low")]

# Fees outside the headline price, as a percent of one year's price
EXTRA_FEES = [(15, "high"), (5, "medium"), (0, "low")]

# A minimum that already costs you money is high. One you are close to is medium.
MINIMUM_CLOSE = 80  # percent of your current seats or spend


def level(number: float, bar: list[tuple[float, str]]) -> str:
    return next(name for at_least, name in bar if number >= at_least)
