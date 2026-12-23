"""Chart elements at the values of the data, and README figures: inside the canvas and all shown."""

import re
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from public_debt import accounting, data, history
from public_debt.charts import debt_and_growth_since_1861 as since_1861
from public_debt.charts import elements, readme
from public_debt.charts.debt_sustainability_and_policy_options import fan, fan_key
from public_debt.charts.fiscal_space_and_sovereign_spreads import spread_key, spread_parts
from public_debt.charts.style import THEMES, render

# --------------------------------------------------------------------------- contributions


@pytest.mark.parametrize("horizontal", [False, True])
def test_stacked_contributions_add_up_to_the_net_change(horizontal):
    table = 100 * accounting.debt_decomposition(data.synthetic.fiscal_dataset())
    t, net = THEMES["dark"], table["change in debt"]
    colors = elements.component_colors(t)
    assert list(colors) == list(elements.COMPONENTS) and len(set(colors.values())) == 5
    _, ax = plt.subplots()
    low, high = elements.contributions(ax, table.index, table, colors, net.name, t, 0.6, horizontal)
    np.testing.assert_allclose(low + high, net)
    assert (low <= 0).all() and (high >= 0).all()
    boxes = [bar.get_bbox() for bar in ax.patches]
    ends = np.array([(b.x0, b.x1) if horizontal else (b.y0, b.y1) for b in boxes])
    ends = np.sort(ends.reshape(5, len(table), 2))  # component, year, both ends
    np.testing.assert_allclose(ends[..., 0].min(axis=0), low)
    np.testing.assert_allclose(ends[..., 1].max(axis=0), high)
    np.testing.assert_allclose(np.diff(ends).sum(axis=(0, 2)), high - low)  # no gaps, no overlaps
    marks = ax.collections[0].get_offsets()[:, 0 if horizontal else 1]
    np.testing.assert_allclose(marks, net)
    key = [part.get_label() for part in elements.contribution_key(colors, "Net change", t=t)]
    assert key == [*elements.COMPONENTS.values(), "Net change"]


def test_rows_state_the_net_change_of_each_period():
    columns = [*elements.COMPONENTS, "change in debt"]
    values = [[5, 6, -3, -4, 1, 5], [-2, 4, -1, -2, 0, -1]]
    table = pd.DataFrame(values, index=["1968-1980", "1981-1991"], columns=columns, dtype=float)
    _, ax = plt.subplots()
    elements.contribution_rows(ax, table)
    notes = {text.get_text(): text.xy for text in ax.texts}
    assert notes == {"net +5": (12.0, 1), "net \u22121": (4.0, 0)}  # at the end of the longest side
    assert [label.get_text() for label in ax.get_yticklabels()] == [
        "1968\u20131980",
        "1981\u20131991",
    ]


# --------------------------------------------------------------------------- elements of two charts


def test_fan_opens_from_the_last_observation():
    years = pd.RangeIndex(2026, 2036)
    levels = {"p5": 80.0, "p25": 90.0, "p50": 100.0, "p75": 110.0, "p95": 120.0}
    percentiles = pd.DataFrame(levels, index=years)
    _, ax = plt.subplots()
    drawn = fan(ax, percentiles, 2025, 95.0)
    assert list(drawn.index) == [2025, *years] and (drawn.loc[2025] == 95.0).all()
    assert drawn.loc[2026:].equals(percentiles.set_axis(drawn.index[1:]))
    median = ax.lines[-1].get_xydata()
    assert tuple(median[0]) == (2025, 95.0) and tuple(median[-1]) == (2035, 100.0)
    key = fan_key(2025)
    outer, inner = (band.get_facecolor()[0][:3] for band in ax.collections)
    np.testing.assert_allclose(
        [key[2].get_facecolor()[:3], key[1].get_facecolor()[:3]], [outer, inner]
    )
    assert key[3].get_label() == "Debt in 2025"


def test_spread_chart_shows_both_parts_and_labels_only_years_in_the_data():
    values = {"actual": [1.0, 4.0, 2.0], "fundamental": [1.2, 3.0, 2.1]}
    frame = pd.DataFrame(values, index=[2010, 2012, 2014])
    frame["residual"] = frame["actual"] - frame["fundamental"]
    _, ax = plt.subplots()
    spread_parts(ax, frame)
    np.testing.assert_allclose([bar.get_height() for bar in ax.patches], frame["residual"])
    assert [text.get_text() for text in ax.texts] == ["Euro-area crisis"]
    assert ax.texts[0].xy == (2012, 4.0) and len(spread_key()) == 3
    _, ax = plt.subplots()
    spread_parts(ax, frame, events=False)  # synthetic data have no history to label
    assert not ax.texts and len(ax.lines) == 3


def test_falls_of_the_debt_have_the_colour_of_their_driver():
    t = THEMES["dark"]
    path = [1.0, 0.8, 1.2, 1.15, 1.1, 1.0, 0.95, 0.9, 0.8, 0.7, 1.1]
    debt = pd.Series(path, index=range(1911, 1922))
    falls = history.phases(debt).query("change < 0")
    drivers = pd.Series(["stock-flow adjustment", "primary deficit"], ["1911-1912", "1913-1920"])
    assert list(falls.index) == list(drivers.index)
    _, ax = plt.subplots()
    since_1861.debt_falls(ax, debt, falls, drivers, t)
    colors = since_1861.driver_colors(t)
    assert set(colors) == set(since_1861.DRIVERS)
    bands = [(b.get_x(), b.get_x() + b.get_width(), b.get_facecolor()[:3]) for b in ax.patches]
    assert bands == [
        (1911, 1912, colors["stock-flow adjustment"]),
        (1913, 1920, colors["primary deficit"]),
    ]
    assert [a.get_text() for a in ax.texts] == [
        "\u221220",
        "\u221250",
        "1913\n120%",
        "1920\n70%",
    ]
    assert [a.get_va() for a in ax.texts[2:]] == ["bottom", "top"]  # above a peak, below a trough
    key = since_1861.debt_falls_key(drivers, t)
    found = ("primary deficit", "stock-flow adjustment")
    assert [(part.get_label(), part.get_facecolor()[:3]) for part in key] == [
        (since_1861.DRIVERS[driver], colors[driver]) for driver in found
    ]


# --------------------------------------------------------------------------- README figures


@pytest.fixture(scope="module")
def inputs():
    return readme.Inputs(official=False, n_paths=2_000)


@pytest.mark.parametrize("name", list(readme.FIGURES))
def test_readme_figures_fit_the_canvas_in_both_modes(name, inputs, tmp_path, monkeypatch):
    monkeypatch.setenv("RESEARCH_CHART_WIDTH_PX", "800")
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        paths = render(readme.FIGURES[name], name, tmp_path, inputs)
    assert [p.name for p in paths] == [f"{name}-{mode}.png" for mode in THEMES]


def test_the_readme_shows_every_figure_with_a_description():
    root = data.repository_root()
    text = (root / "README.md").read_text(encoding="utf-8")
    picture = (
        r'srcset="docs/figures/(\w+)-dark\.png">\s*'
        r'<img alt="[^"]{80,}" src="docs/figures/(\w+)-light\.png">'
    )
    shown = [dark for dark, light in re.findall(picture, text) if dark == light]
    assert sorted(shown) == sorted(readme.FIGURES)
    files = (root / "docs" / "figures").glob("*.png")
    assert {f.stem.rsplit("-", 1)[0] for f in files} == set(readme.FIGURES)
