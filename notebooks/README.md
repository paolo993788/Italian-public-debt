# Notebooks

<div align="justify">

Store notebooks here, grouped by topic. Each notebook states its language and version, its dependencies, its data sources and, where relevant, the order in which the notebooks should be run.

Before publishing a notebook, restart the kernel and run all cells in order. Remove outputs that contain confidential data or credentials, as well as unnecessarily large results, and save generated files to `outputs/`.

A cell takes one step: it prepares the data, calls the module of the topic or shows a result. The figures of a notebook are functions of the module of [`charts/`](../scripts/public_debt/public_debt/charts) with the same name.

Add every published notebook to the catalogue in the [main README](../README.md).

The notebooks of this repository are numbered in reading order: `debt_dynamics/01`, `public_accounts/02`, `growth_drivers/03`, `sustainability/04`, `sustainability/05`, `debt_dynamics/06`, `debt_dynamics/07`. Notebooks 6 and 7 extend the history of notebook 1 back to 1968 and to 1861 and can be read right after it.

Notebooks are published with their outputs, produced by a full run on official data, so that tables and charts can be read on GitHub without running them. `r_crosschecks/` contains R notebooks that verify the main results with independent R packages.

</div>
