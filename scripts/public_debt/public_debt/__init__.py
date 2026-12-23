"""Italian public debt and GDP: accounting, fiscal analysis and debt sustainability.

In reading order:

- `data`: official loaders by source, and synthetic stand-ins with the same functions;
- `accounting`: identity of the debt ratio, contributions to its change and counterfactual paths;
- `history`: long-run datasets, eras, rises and falls since 1861;
- `growth`: where the growth of GDP per capita comes from;
- `fiscal`: cyclical adjustment, fiscal stance and fiscal reaction functions;
- `fiscal_space`: panel estimates, debt limits and sovereign spreads;
- `var` and `dsa`: shocks, projections, fan charts and size of an adjustment, with the C++ engine;
- `charts`: style, shared elements and one module with the figures of each notebook;
- `notebook`: what every notebook does at the start, after a chart and after a table.

The compiled extension `public_debt._core` projects the debt ratio and runs the simulations.
"""

__version__ = "0.1.0"

try:
    from . import _core  # noqa: F401
except ImportError as exc:  # pragma: no cover - depends on the local build
    _core = None
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

HAS_CPP = _core is not None


def require_cpp():
    """Return the compiled extension or raise an informative error."""
    if _core is None:
        raise ImportError(
            "The C++ extension public_debt._core is not built. From the repository root run "
            "`python -m pip install -e scripts/public_debt` (a C++17 compiler is required)."
        ) from _IMPORT_ERROR
    return _core
