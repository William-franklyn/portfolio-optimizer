"""Every assumption lives here, so there is one place to read or change them."""

PORTFOLIO = 100_000_000   # dollars to invest
HOUSE_CASH = 12_000_000   # cash the family needs soon, to buy a house

# One low-cost fund stands in for each kind of investment.
FUNDS = {
    "SPY": "US stocks",
    "EFA": "Foreign stocks",
    "AGG": "US bonds",
    "GLD": "Gold",
    "VNQ": "Real estate",
    "BIL": "Cash (T-bills)",
}
CASH = "BIL"

# The family's rules, as the smallest and largest share allowed in each fund.
MAX_SHARE = 0.30
RULES = {ticker: (0.0, MAX_SHARE) for ticker in FUNDS}
RULES["VNQ"] = (0.0, 0.10)                          # they already own property
RULES[CASH] = (HOUSE_CASH / PORTFOLIO, MAX_SHARE)   # the house money stays in cash

# The same rules if the family weren't buying a house (the switch on the website).
NO_HOUSE_RULES = {**RULES, CASH: (0.0, MAX_SHARE)}

# The past exaggerates: a fund that did great may just have been lucky. So each
# growth estimate (except cash) is pulled this far toward the funds' average.
# 0 = trust the past fully, 1 = assume every fund grows the same.
SHRINK = 0.5

MONTHS = 12
POINTS = 21   # how many portfolios to save along the curve (slider positions)

# Bad times to replay: (last month-end before the fall, last month-end of it).
CRISES = {
    "2008 financial crisis": ("2007-10", "2009-02"),
    "COVID crash, 2020": ("2019-12", "2020-03"),
    "Rate hikes, 2022": ("2021-12", "2022-09"),
}
