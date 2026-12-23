"""Download the official data used by the notebooks.

python -m public_debt.data --geo IT
"""

from __future__ import annotations

import argparse

from . import eurostat, osservatorio_cpi
from .cache import cache_dir


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description="Download the official datasets used by the notebooks."
    )
    parser.add_argument("--geo", default="IT", help="Eurostat code of the country")
    geo = parser.parse_args(argv).geo
    fiscal = eurostat.fiscal_dataset(geo, refresh=True)
    print(f"Fiscal dataset {geo}: {fiscal.index.min()}-{fiscal.index.max()}")
    eurostat.government_accounts(refresh=True)
    eurostat.cofog_expenditure(refresh=True)
    eurostat.bond_yields(refresh=True)
    eurostat.labour_and_population(geo, refresh=True)
    eurostat.structural_indicators(refresh=True)
    eurostat.government_financial_transactions(geo, refresh=True)
    print(f"Eurostat datasets cached in {cache_dir('eurostat')}")
    history = osservatorio_cpi.historical_series(refresh=True)
    print(f"Historical series: {history.index.min()}-{history.index.max()}")


if __name__ == "__main__":
    main()
