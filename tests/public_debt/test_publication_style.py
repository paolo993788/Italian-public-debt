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
