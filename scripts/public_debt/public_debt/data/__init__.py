"""Data on public finances and the macroeconomy, by source.

- `eurostat`: government accounts, national accounts, yields and labour market, from 1995;
- `imf`: World Economic Outlook and *Public Finances in Modern History*, from 1861;
- `ameco`: debt, GDP and deflator of the European Commission, from 1960;
- `osservatorio_cpi`: Italy's public finances since 1861;
- `synthetic`: random stand-ins with the same functions, for the tests and the offline mode;
- `cache`: folders of the downloaded files.

All the sources allow free reuse with acknowledgement. Fiscal ratios are fractions of GDP and rates
are decimals, unless a function says percent.
"""

from . import synthetic
from .ameco import ameco_long_run
from .cache import cache_dir, repository_root
from .eurostat import (
    COFOG,
    ITEMS,
    NAMES,
    PEERS,
    bond_yields,
    cofog_expenditure,
    fiscal_dataset,
    government_accounts,
    government_financial_transactions,
    labour_and_population,
    panel_dataset,
    real_growth,
    structural_indicators,
)
from .imf import debt_projection, imf_panel, imf_series, public_finances_in_modern_history
from .osservatorio_cpi import historical_series

__all__ = [
    "COFOG",
    "ITEMS",
    "NAMES",
    "PEERS",
    "ameco_long_run",
    "bond_yields",
    "cache_dir",
    "cofog_expenditure",
    "debt_projection",
    "fiscal_dataset",
    "government_accounts",
    "government_financial_transactions",
    "historical_series",
    "imf_panel",
    "imf_series",
    "labour_and_population",
    "panel_dataset",
    "public_finances_in_modern_history",
    "real_growth",
    "repository_root",
    "structural_indicators",
    "synthetic",
]
