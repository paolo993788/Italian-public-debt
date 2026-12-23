"""Chart elements shared by the README figures and the notebooks."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from public_debt import accounting, charts, history, synthetic  # noqa: E402
from public_debt.figstyle import THEMES, figure_headline, notebook_style  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_matplotlib():
    with plt.rc_context():
        yield
    plt.close("all")


@pytest.mark.parametrize("horizontal", [False, True])
def test_stacked_contributions_add_up_to_the_net_change(horizontal):
    table = 100 * accounting.debt_decomposition(synthetic.fiscal_dataset())
    t = THEMES["dark"]
    colors = charts.component_colors(t)
    assert list(colors) == list(charts.COMPONENTS) and len(set(colors.values())) == 5
    ax = plt.subplots()[1]
    low, high = charts.contributions(ax, table.index, table, colors, "change in debt", t, horizontal=horizontal)
    assert np.allclose(low + high, table["change in debt"]) and (low <= 0).all() and (high >= 0).all()
    ends = np.array([[b.get_x(), b.get_x() + b.get_width()] if horizontal else [b.get_y(), b.get_y() + b.get_height()]
                     for b in ax.patches]).reshape(5, len(table), 2)                       # component, year, both ends
    assert np.allclose(ends.min(axis=(0, 2)), low) and np.allclose(ends.max(axis=(0, 2)), high)
    lengths = np.sort(np.abs(ends[..., 1] - ends[..., 0]).sum(axis=0))
    assert np.allclose(lengths, np.sort(high - low))                                       # no gaps and no overlaps
    marks = ax.collections[0].get_offsets()[:, 0 if horizontal else 1]
    assert np.allclose(marks, table["change in debt"])
    key = [h.get_label() for h in charts.contribution_key(colors, "Net change", t=t)]
    assert key == [*charts.COMPONENTS.values(), "Net change"]


def test_fan_opens_from_the_last_observation():
    years = pd.RangeIndex(2026, 2036)
    levels = {"p5": 80.0, "p25": 90.0, "p50": 100.0, "p75": 110.0, "p95": 120.0}
    percentiles = pd.DataFrame({name: np.full(len(years), v) for name, v in levels.items()}, index=years)
    ax = plt.subplots()[1]
    drawn = charts.fan(ax, percentiles, 2025, 95.0)
    assert list(drawn.index) == [2025, *years] and (drawn.loc[2025] == 95.0).all()
    assert drawn.loc[2026:].equals(percentiles.set_axis(drawn.index[1:]))
    median = ax.lines[-1].get_xydata()
    assert tuple(median[0]) == (2025, 95.0) and tuple(median[-1]) == (2035, 100.0)
    key = charts.fan_key(2025)
    bands = [tuple(np.round(c.get_facecolor()[0][:3], 6)) for c in ax.collections]          # outer, then inner band
    shown = [tuple(np.round(key[k].get_facecolor()[:3], 6)) for k in (2, 1)]
    assert bands == shown and key[3].get_label() == "Debt in 2025"


def test_spread_chart_shows_both_parts_and_labels_only_years_in_the_data():
    frame = pd.DataFrame({"actual": [1.0, 4.0, 2.0], "fundamental": [1.2, 3.0, 2.1]}, index=[2010, 2012, 2014])
    frame["residual"] = frame["actual"] - frame["fundamental"]
    ax = plt.subplots()[1]
    charts.spread_parts(ax, frame)
    assert np.allclose([b.get_height() for b in ax.patches], frame["residual"])
    assert [a.get_text() for a in ax.texts] == ["Euro-area crisis"] and ax.texts[0].xy == (2012, 4.0)
    assert len(charts.spread_key()) == 3
    ax = plt.subplots()[1]
    charts.spread_parts(ax, frame, events=False)                 # synthetic data have no history to label
    assert not ax.texts and len(ax.lines) == 3


def test_source_note_sits_under_the_plot_at_the_left_edge_of_the_title():
    notebook_style()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(pd.Series([1.0, 2.0]))
    charts.source_note(fig, "Source: Eurostat")
    figure_headline(fig, "Title", "Subtitle")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    note = next(a for a in fig.texts if a.get_text() == "Source: Eurostat").get_window_extent(renderer)
    title = next(a for a in fig.texts if a.get_text() == "Title").get_window_extent(renderer)
    assert abs(note.x0 - title.x0) <= 2.0 and note.y1 < ax.get_tightbbox(renderer).y0 and note.y0 >= 0
    charts.source_note(fig, "Source: Eurostat", official=False)
    assert any("not statistics about Italy" in a.get_text() for a in fig.texts)


def test_falls_of_the_debt_have_the_colour_of_their_driver():
    t = THEMES["dark"]
    debt = pd.Series([1.0, 0.8, 1.2, 0.9, 0.7, 1.1], range(2000, 2006))
    falls = history.phases(debt).query("change < 0")
    assert list(falls.index) == ["2000-2001", "2002-2004"]
    drivers = pd.Series({"2000-2001": "stock-flow adjustment", "2002-2004": "primary deficit"})
    ax = plt.subplots()[1]
    charts.debt_falls(ax, debt, falls, drivers, marks=[2002, 2004], t=t)
    colors = charts.driver_colors(t)
    assert set(colors) == set(charts.FALL_DRIVERS)
    spans = [(b.get_x(), b.get_x() + b.get_width(), b.get_facecolor()[:3]) for b in ax.patches]
    assert spans == [(2000, 2001, colors["stock-flow adjustment"]), (2002, 2004, colors["primary deficit"])]
    texts = [a.get_text() for a in ax.texts]
    assert texts == ["\u221220", "\u221250", "2002\n120%", "2004\n70%"]
    assert [a.get_va() for a in ax.texts[2:]] == ["bottom", "top"]                       # above a peak, below a trough
    key = charts.debt_falls_key(drivers, t)
    assert [(k.get_label(), k.get_facecolor()[:3]) for k in key] == [
        (charts.FALL_DRIVERS[d], colors[d]) for d in ("primary deficit", "stock-flow adjustment")]
