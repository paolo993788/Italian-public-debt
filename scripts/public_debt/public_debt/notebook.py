"""What every notebook does at the start, after a chart and after a table."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import matplotlib.pyplot as plt
import pandas as pd

from . import __version__, data
from .charts.style import notebook_style, source

PLACEHOLDER = "Synthetic placeholder data, not statistics about Italy"


@dataclass(frozen=True)
class Run:
    """Where the data of a notebook come from and where its results go."""

    data: ModuleType
    output: Path

    @property
    def official(self) -> bool:
        """Whether the data are the official ones."""
        return self.data is not data.synthetic

    def show(self, figure, name: str) -> None:
        """Display a chart and save a copy; with synthetic data the source line says so."""
        if not self.official:
            source(figure, PLACEHOLDER)
        figure.savefig(self.output / f"{name}.png", dpi=150)
        plt.show()

    def save(self, table: pd.DataFrame, name: str) -> None:
        """Save a table as CSV."""
        table.to_csv(self.output / f"{name}.csv")


def start(folder: str, decimals: int = 2) -> Run:
    """Set the style of charts and tables, the folder of the results and the source of the data.

    The results go to `outputs/<folder>/`.

    PUBLIC_DEBT_DATA_MODE is "official" (Eurostat, AMECO, IMF, Osservatorio CPI) by default and
    "synthetic" for an offline run on random data.
    """
    mode = os.environ.get("PUBLIC_DEBT_DATA_MODE", "official")
    if mode not in ("official", "synthetic"):
        raise ValueError(f"PUBLIC_DEBT_DATA_MODE is {mode!r}: use 'official' or 'synthetic'")
    output = data.repository_root() / "outputs" / folder
    output.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.float_format", lambda x: f"{x:,.{decimals}f}")
    notebook_style()
    print(f"public_debt {__version__} | data mode: {mode}")
    if mode == "synthetic":
        print("WARNING: synthetic data. Tables and charts are placeholders, not statistics.")
    return Run(data if mode == "official" else data.synthetic, output)
