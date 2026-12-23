# R cross-checks

<div align="justify">

Notebooks written in R that recompute the key results of the Python notebooks with independent R packages, starting again from the
official data, and compare the two implementations number by number. They also add analyses that are standard in R.

| Notebook | Question | Data |
| :--- | :--- | :--- |
| [`fiscal_econometrics_r.ipynb`](fiscal_econometrics_r.ipynb) | Do R's econometric packages reproduce the decomposition, output gap and fiscal reaction estimates, and when did fiscal regimes change? | Eurostat `gov_10dd_edpt1`, `nama_10_gdp` |

The notebooks hold the analysis; the rest is in three files of this folder:

| File | Content |
| :--- | :--- |
| [`common.R`](common.R) | Folders, comparison with the Python package and style of the charts |
| [`fiscal_econometrics.R`](fiscal_econometrics.R) | Eurostat data and figures of the notebook with the same name |
| [`fiscal_econometrics.py`](fiscal_econometrics.py) | Results of the Python package for the comparison, printed as JSON |

## Requirements

- R 4.2 or later (developed with R 4.3.3) and the packages listed in [`install_packages.R`](install_packages.R): `IRkernel`, `jsonlite`, `ggplot2`, `mFilter`, `sandwich`, `lmtest`, `strucchange`.
- For the comparison with the Python results, the Python environment of the repository (see the main README). The notebook runs the
  interpreter in the `PYTHON` environment variable, or `.venv` in the repository root, or `python3` on the `PATH`; if none has the
  package installed, the comparison cells are skipped and the R results are still shown.

## Run

```bash
Rscript notebooks/r_crosschecks/install_packages.R      # once: packages and the Jupyter kernel "R"
```

Then open the notebook in Visual Studio Code (extension *Jupyter*) or Jupyter and select the kernel **R**. It reads the files of this folder, so it runs from here, as both programs do. Downloads are cached in
`data/raw/r/` (ignored by Git). The notebook is published with the outputs of a December 2026 run on official data (second 2026 EDP notification of 21 October,
`nama_10_gdp` updated on 9 December 2026), with nominal GDP in national currency (`CP_MNAC`) as in the Python package.

</div>
