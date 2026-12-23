"""Results of the Python package that fiscal_econometrics_r.ipynb compares with R, as JSON."""

import json

import numpy as np

from public_debt import accounting, data, fiscal


def values(column) -> list:
    """The numbers of a column, with null where one is missing."""
    return [float(v) if np.isfinite(v) else None for v in column]


italy = data.fiscal_dataset("IT")
gap = fiscal.output_gap((1 + italy["real_growth"].fillna(0)).cumprod())
contributions = accounting.debt_decomposition(italy).reindex(italy.index)
columns = ["debt", "balance", "interest", "real_growth", "inflation", "effective_rate"]

pandemic, credits = {"pandemic": [2020, 2021]}, {"tax credits": [2022, 2023]}
specifications = {
    "full sample": {},
    "pandemic dummy 2020-2021": {"dummies": pandemic},
    "pandemic and tax-credit dummies": {"dummies": pandemic | credits},
    "pre-pandemic sample": {"years": (int(italy.index.min()), 2019)},
}
bohn = {}
for name, options in specifications.items():
    table = fiscal.fiscal_reaction(italy, gap, **options)
    errors = table["std. error (Newey-West)"]
    bohn[name] = {"coef": values(table["coefficient"]), "se": values(errors)}

print(
    json.dumps({
        "year": [int(year) for year in italy.index],
        "fiscal": {name: values(italy[name]) for name in columns},
        "decomposition": {name: values(contributions[name]) for name in contributions},
        "gap": values(gap),
        "bohn": bohn,
    })
)
