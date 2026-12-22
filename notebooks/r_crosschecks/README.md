# R cross-checks

<div align="justify">

Notebooks written in R that recompute the key results of the Python notebooks with independent R packages, starting again from the
official data, and compare the two implementations number by number. They also add analyses that are standard in R.

| Notebook | Question | Data |
| :--- | :--- | :--- |
| [`fiscal_econometrics_r.ipynb`](fiscal_econometrics_r.ipynb) | Do R's econometric packages reproduce the decomposition, output gap and fiscal reaction estimates, and when did fiscal regimes change? | Eurostat `gov_10dd_edpt1`, `nama_10_gdp` |

## Requirements

- R 4.2 or later (developed with R 4.3.3) and the packages listed in [`install_packages.R`](install_packages.R): `IRkernel`, `jsonlite`, `ggplot2`, `mFilter`, `sandwich`, `lmtest`, `strucchange`.
- For the comparison with the Python results, the Python environment of the repository (see the main README). The notebook runs the
  interpreter in the `PYTHON` environment variable, or `.venv` in the repository root, or `python3` on the `PATH`; if none has the
  package installed, the comparison cells are skipped and the R results are still shown.

## Run

```bash
Rscript notebooks/r_crosschecks/install_packages.R      # once: packages and the Jupyter kernel "R"
```

Then open the notebook in Visual Studio Code (extension *Jupyter*) or Jupyter and select the kernel **R**. Downloads are cached in
`data/raw/r/` (ignored by Git). The notebook is published with the outputs of a December 2026 run on official data (second 2026 EDP notification of 21 October,
`nama_10_gdp` updated on 9 December 2026), with nominal GDP in national currency (`CP_MNAC`) as in the Python package.

</div>
