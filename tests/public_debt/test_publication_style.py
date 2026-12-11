"""Check export compatibility and figure-level text fitting."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import pandas as pd
from public_debt.figstyle import header, headline, label_ends, new_figure, notebook_style, render, THEMES, _fit_figure_text


def builder(t):
    fig, ax = new_figure(t)
    ax.plot([0, 1, 2], [1, 2, 1], label="Observed")
    header(fig, t, "Observed and fitted values", "Illustrative series", "Source: synthetic test data")
    return fig


def test_publication_export(tmp_path, monkeypatch):
    monkeypatch.setenv("RESEARCH_CHART_WIDTH_PX", "1200")
    monkeypatch.setenv("RESEARCH_CHART_SVG", "1")
    paths = render(builder, "publication", tmp_path)
    assert [p.name for p in paths] == ["publication-light.png", "publication-dark.png"]
    for p in paths:
        with Image.open(p) as image:
            assert image.width == 1200
        assert p.with_suffix(".svg").exists()


def test_figure_text_fits():
    fig = builder(THEMES["light"])
    try:
        _fit_figure_text(fig)
        renderer = fig.canvas.get_renderer()
        for artist in fig.texts:
            box = artist.get_window_extent(renderer)
            assert box.x0 >= 0 and box.y0 >= 0
            assert box.x1 <= fig.bbox.x1 and box.y1 <= fig.bbox.y1
    finally:
        plt.close(fig)


def test_headline_key_sits_between_subtitle_and_plot():
    with plt.rc_context():
        notebook_style()
        fig, ax = plt.subplots(figsize=(8, 4))
        try:
            first, = ax.plot([0, 1], [0, 1], label="First series")
            band = ax.fill_between([0, 1], 0, 0.5, label="Band")
            headline(ax, "Title", "Subtitle", key=[first, band])
            fig.canvas.draw()
            plot, key = ax.get_window_extent(), ax.get_legend().get_window_extent()
            subtitle = next(t for t in ax.texts if t.get_text() == "Subtitle").get_window_extent()
            title = ax.title.get_window_extent()
            assert plot.y1 <= key.y0 and key.y1 <= subtitle.y0 and subtitle.y1 <= title.y0
            assert [t.get_text() for t in ax.get_legend().get_texts()] == ["First series", "Band"]
        finally:
            plt.close(fig)


def test_end_labels_are_spread_and_linked_to_their_lines():
    with plt.rc_context():
        notebook_style()
        fig, ax = plt.subplots(figsize=(8, 4))
        try:
            a, b = pd.Series([1.0, 2.0], index=[2000, 2001]), pd.Series([1.0, 2.01], index=[2000, 2001])
            ax.plot(a.index, a.values)
            ax.plot(b.index, b.values)
            ax.set_xlim(1999.5, 2001.5)
            label_ends(ax, {"a": a, "b": b}, {"a": "C0", "b": "C1"}, leader=True)
            fig.canvas.draw()
            boxes = [t.get_window_extent() for t in ax.texts if t.get_text()]
            assert len(boxes) == 2 and not boxes[0].overlaps(boxes[1])
            leaders = [t for t in ax.texts if not t.get_text() and t.arrow_patch is not None]
            assert len(leaders) >= 1
        finally:
            plt.close(fig)


# --------------------------------------------------------------------------- palette and README layout

def _oklab(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return _oklab_linear([c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb])


def _oklab_linear(rgb):
    r, g, b = rgb
    lms = [0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
           0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
           0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b]
    l_, m_, s_ = (max(v, 0.0) ** (1 / 3) for v in lms)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def _linear(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]


def _contrast(a, b):
    lum = [0.2126 * r + 0.7152 * g + 0.0722 * bb for r, g, bb in (_linear(a), _linear(b))]
    hi, lo = max(lum), min(lum)
    return (hi + 0.05) / (lo + 0.05)


# Machado, Oliveira and Fernandes (2009) simulation of protanopia and deuteranopia at severity 1 (linear RGB),
# the model used by the data-visualisation palette validator that calibrated these thresholds.
_CVD = {"protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
        "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]}


def _delta_e(a, b, cvd=None):
    def lab(h):
        rgb = _linear(h)
        if cvd:
            rgb = [min(max(sum(m * c for m, c in zip(row, rgb)), 0.0), 1.0) for row in _CVD[cvd]]
        return _oklab_linear(rgb)
    return 100 * sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))) ** 0.5


def test_categorical_palette_passes_the_colour_checks_in_both_modes():
    bands = {"light": (0.43, 0.78), "dark": (0.48, 0.70)}
    for mode, t in THEMES.items():
        series = t["series"]
        for color in series:
            L, a, b = _oklab(color)
            assert bands[mode][0] <= L <= bands[mode][1], (mode, color, L)     # lightness band of the mode
            assert (a * a + b * b) ** 0.5 >= 0.10, (mode, color)                # chroma: reads as a hue, not grey
            assert _contrast(color, t["surface"]) >= 3.0, (mode, color)         # visible against the surface
        for left, right in zip(series, series[1:]):                             # neighbours in the fixed order
            assert _delta_e(left, right) >= 15.0, (mode, left, right)
            assert min(_delta_e(left, right, "protan"), _delta_e(left, right, "deutan")) >= 8.0, (mode, left, right)
        assert _contrast(t["residual"], t["surface"]) >= 3.0


def test_compose_reads_title_subtitle_key_plot_source_from_one_left_edge():
    from matplotlib.lines import Line2D
    from public_debt.figstyle import compose
    t = THEMES["light"]
    with plt.rc_context():
        fig = plt.figure(figsize=(10, 5))
        ax = fig.add_axes([0.1, 0.1, 0.8, 0.7])
        ax.plot([2000, 2010, 2020], [100, 120, 135])
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
        parts = compose(fig, ax, t, "A takeaway title", "What is plotted, in which units", "Source: synthetic test data",
                        key=[Line2D([], [], color="k", label="Series")], gutter=1.0)
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        title, subtitle, key, source = (parts[k].get_window_extent(r) for k in ("title", "subtitle", "key", "source"))
        plot = ax.get_window_extent(r)
        assert title.y0 > subtitle.y1 and subtitle.y0 > key.y1 and key.y0 > plot.y1 and plot.y0 > source.y1
        labels = [lab.get_window_extent(r) for lab in ax.get_yticklabels() if lab.get_text()]
        left = min(box.x0 for box in labels)
        for box in (title, subtitle, key, source):
            assert abs(box.x0 - left) <= 3.0                                     # one left edge, within 3 pixels
        assert fig.bbox.x1 - plot.x1 >= 1.0 * fig.dpi                            # the gutter is kept free
        plt.close(fig)


def test_readme_figures_draw_on_synthetic_data(tmp_path, monkeypatch):
    import warnings
    from public_debt import readme_figures as rf
    monkeypatch.setenv("RESEARCH_CHART_WIDTH_PX", "1000")
    monkeypatch.delenv("RESEARCH_CHART_SVG", raising=False)
    inputs = {"main": rf.load(official=False, n_paths=400), "spreads": rf.load_spreads(official=False)}
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)                           # text overflowing the canvas fails
        for name, (builder, key) in rf.FIGURES.items():
            paths = render(builder, name, tmp_path, inputs[key])
            assert [p.name for p in paths] == [f"{name}-light.png", f"{name}-dark.png"]
