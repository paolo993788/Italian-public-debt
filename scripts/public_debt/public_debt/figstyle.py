"""Shared chart conventions for README figures and research notebooks."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

THEMES = {
    "light": {
        "surface": "#fcfcfb", "ink": "#0b0b0b", "ink2": "#52514e", "muted": "#898781",
        "grid": "#e1e0d9", "axis": "#c3c2b7", "neutral": "#f0efec",
        "series": ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"],
        "negative": "#e34948", "band": (0.12, 0.24),
    },
    "dark": {
        "surface": "#1a1a19", "ink": "#ffffff", "ink2": "#c3c2b7", "muted": "#898781",
        "grid": "#2c2c2a", "axis": "#383835", "neutral": "#383835",
        "series": ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181"],
        "negative": "#e66767", "band": (0.24, 0.45),
    },
}

# Research publication style, revision 1.
# Retain the five categorical positions and the actuarial ordinal palette.
THEMES["light"].update({
    "surface": "#ffffff", "ink": "#162738", "ink2": "#445566", "muted": "#566574",
    "grid": "#dce2e7", "axis": "#778594", "neutral": "#e8edf1",
    "series": ["#24547a", "#b05a2a", "#18756b", "#947019", "#80518b"],
    "negative": "#ad3838", "band": (0.12, 0.23),
})
THEMES["dark"].update({
    "surface": "#111c27", "ink": "#edf2f7", "ink2": "#c7d2de", "muted": "#a9b8c6",
    "grid": "#304050", "axis": "#8292a3", "neutral": "#304050",
    "series": ["#84b8e4", "#eea46e", "#6bc6b5", "#e4c36e", "#d5a5df"],
    "negative": "#f18a86", "band": (0.20, 0.35),
})

# Revision 2. The same five hues in the same order, stepped for each mode so that every slot passes the
# categorical checks of the data-visualisation palette validator (OKLCH lightness band, chroma of at least 0.10,
# adjacent colour-vision separation, contrast of at least 3:1 with the surface); see docs/figure-style.md.
# The revision 1 dark steps were too light and too grey for their band, which read as pastel. The dark surface is
# GitHub's dark canvas, so the README charts sit on the page without a visible box. `residual` is a neutral for
# residual items such as stock-flow adjustments, as in IMF and European Commission debt decompositions.
THEMES["light"].update({
    "grid": "#e3e8ec", "neutral": "#eef2f5", "residual": "#8c96a0",
    "series": ["#0a5f96", "#b25722", "#00826f", "#a2790d", "#7f4b8c"],
})
THEMES["dark"].update({
    "surface": "#0d1117", "ink": "#e6edf3", "ink2": "#b8c2cc", "muted": "#8b949e",
    "grid": "#262c36", "axis": "#6e7681", "neutral": "#161b22", "residual": "#7d8590",
    "series": ["#4496d6", "#d97742", "#17ac9d", "#bc912b", "#af76bd"],
    "negative": "#f0766f", "band": (0.22, 0.40),
})

WIDTH, DPI = 10.0, 240
# Matplotlib bundles both the regular and bold faces.
SANS = ["DejaVu Sans"]


def rc(t: dict) -> dict:
    return {
        "figure.facecolor": t["surface"], "axes.facecolor": t["surface"], "savefig.facecolor": t["surface"],
        "font.family": "sans-serif", "font.sans-serif": SANS, "font.size": 10.5,
        "text.color": t["ink"], "axes.labelcolor": t["ink2"], "xtick.color": t["muted"], "ytick.color": t["muted"],
        "xtick.labelcolor": t["ink2"], "ytick.labelcolor": t["ink2"],
        "axes.edgecolor": t["axis"], "axes.linewidth": 0.8, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": t["grid"], "grid.linewidth": 0.65, "grid.linestyle": "-",
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "xtick.major.size": 0, "ytick.major.size": 0, "xtick.minor.size": 0, "ytick.minor.size": 0,
        "xtick.major.pad": 6, "ytick.major.pad": 6, "axes.axisbelow": True,
        "lines.linewidth": 1.8, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "legend.frameon": False, "legend.fontsize": 9.5, "legend.labelcolor": t["ink2"],
        "axes.prop_cycle": plt.cycler(color=t["series"]),
    }


def new_figure(t: dict, height=4.6, ncols=1, sharey=False, width=WIDTH):
    fig, axes = plt.subplots(1, ncols, figsize=(width, height), sharey=sharey)
    fig.subplots_adjust(left=0.07, right=0.86, top=0.80, bottom=0.14, wspace=0.18)
    return fig, axes


def header(fig, t: dict, title: str, subtitle: str | None = None, source: str | None = None):
    """Set a figure heading, measurement context and source in editorial order."""
    fig.text(0.07, 0.955, title, fontsize=15, weight="bold", color=t["ink"], ha="left", va="top")
    if subtitle:
        fig.text(0.07, 0.887, subtitle, fontsize=10, color=t["ink2"], ha="left", va="top")
    if source:
        fig.text(0.07, 0.025, source, fontsize=8.5, color=t["muted"], ha="left", va="bottom")


MINUS = "\u2212"   # typographic minus sign
MARGIN = 0.32        # outer margin of README figures, inches


def signed(value: float, decimals: int = 1) -> str:
    """Number with an explicit sign and a typographic minus: +3.3, \u22121.1, 0."""
    if round(value, decimals) == 0:
        return "0"
    return f"{value:+.{decimals}f}".replace("-", MINUS)


def text_width(fig, text: str, fontsize: float, weight: str = "normal") -> float:
    """Width of `text` in inches, measured with the figure's renderer."""
    probe = fig.text(0, 0, text, fontsize=fontsize, weight=weight)
    try:
        return probe.get_window_extent(renderer=fig.canvas.get_renderer()).width / fig.dpi
    finally:
        probe.remove()


def compose(fig, axes, t: dict, title: str, subtitle: str | None = None, source: str | None = None, key=None,
            key_cols: int | None = None, gutter: float = 0.0, wspace: float = 0.45, panel_lines: int = 0) -> dict:
    """Lay out a README figure in reading order: title, subtitle, colour key, plot(s), source.

    Title, subtitle, key and source start at the outer margin, and each row of plots starts right after its y tick
    labels, which are measured, so that everything shares one left edge. `gutter` (inches) stays free to the right
    of each plot for direct labels, and `panel_lines` reserves room for that many lines of panel title above each
    plot. Call it after the axes are drawn and formatted, and add direct labels afterwards. Returns the artists.
    """
    axes = list(np.atleast_1d(axes))
    width, height = fig.get_size_inches()
    pt = 1 / 72
    x0, y = MARGIN / width, 1 - 0.24 / height
    out = {"title": fig.text(x0, y, title, fontsize=15.5, weight="bold", color=t["ink"], ha="left", va="top")}
    y -= (15.5 * 1.22 * (title.count("\n") + 1) + 6) * pt / height
    if subtitle:
        out["subtitle"] = fig.text(x0, y, subtitle, fontsize=10.5, color=t["ink2"], ha="left", va="top", linespacing=1.35)
        y -= (10.5 * 1.35 * (subtitle.count("\n") + 1) + 10) * pt / height
    if key:
        out["key"] = fig.legend(handles=key, loc="upper left", bbox_to_anchor=(x0, y), bbox_transform=fig.transFigure,
                                ncol=key_cols or len(key), frameon=False, borderaxespad=0, borderpad=0, fontsize=9.5,
                                handlelength=1.7, handleheight=0.9, handletextpad=0.6, columnspacing=2.0,
                                labelcolor=t["ink2"])
        fig.canvas.draw()
        y = out["key"].get_window_extent().transformed(fig.transFigure.inverted()).y0
    top = y - (14 + (panel_lines * 10.5 * 1.35 + 6 if panel_lines else 0)) * pt / height
    base = 0.16 / height
    if source:
        out["source"] = fig.text(x0, base, source, fontsize=8.5, color=t["muted"], ha="left", va="bottom")
        base += (8.5 * 1.25 + 14) * pt / height
    else:
        base += 8 * pt / height
    for _ in range(2):            # tick labels can change once the plots take their final size
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        tall = max((lab.get_window_extent(renderer).height for ax in axes for lab in ax.get_xticklabels()
                    if lab.get_visible() and lab.get_text()), default=0.0) / fig.dpi
        wide = max((lab.get_window_extent(renderer).width for lab in axes[0].get_yticklabels()
                    if lab.get_visible() and lab.get_text()), default=0.0) / fig.dpi
        pad = 6 * pt
        bottom = base + (tall + pad if tall else 0.0) / height
        left = x0 + (wide + pad if wide else 0.0) / width
        n = len(axes)
        span = 1 - MARGIN / width - left - n * gutter / width - (n - 1) * wspace / width
        panel = span / n
        for k, ax in enumerate(axes):
            ax.set_position([left + k * (panel + (gutter + wspace) / width), bottom, panel, top - bottom])
    return out


def direct_labels(ax, t: dict, items, min_gap: float = 13.0, dx: float = 10.0, fontsize: float = 9.5) -> None:
    """Labels right of chosen points, e.g. line ends: `items` is a list of (x, y, text, colour).

    Each point gets a dot with a surface ring; labels are spread vertically to at least `min_gap` points, and a
    hairline links a label that had to move to its point, so labels can sit in the margin right of the plot.
    """
    offsets = label_offsets(ax, [y for _, y, _, _ in items], min_gap=min_gap)
    for (x, y, text, color), dy in zip(items, offsets):
        ax.plot([x], [y], "o", ms=6.5, color=color, mec=t["surface"], mew=1.8, zorder=6, clip_on=False)
        if abs(dy) >= 1.0:
            ax.annotate("", (x, y), xytext=(dx - 2, dy), textcoords="offset points", annotation_clip=False,
                        arrowprops={"arrowstyle": "-", "color": t["muted"], "lw": 0.7, "shrinkA": 0, "shrinkB": 4.5})
        ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=fontsize, color=t["ink2"],
                    va="center", ha="left", annotation_clip=False)


def end_label(ax, t: dict, x, y, text: str, color: str, dy: float = 0.0, dx: float = 6.0):
    """Marker with a surface ring at (x, y) and a label in neutral ink to its right."""
    ax.plot([x], [y], "o", ms=7, color=color, mec=t["surface"], mew=2, zorder=5, clip_on=False)
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=9, color=t["ink2"],
                va="center", ha="left", annotation_clip=False)


def point_label(ax, t: dict, x, y, text: str, color: str, dx=0.0, dy=10.0, ha="center"):
    ax.plot([x], [y], "o", ms=7, color=color, mec=t["surface"], mew=2, zorder=5)
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=9, color=t["ink2"], ha=ha,
                va="bottom" if dy >= 0 else "top")


def band(ax, x, lo, hi, color: str, alpha: float):
    ax.fill_between(x, lo, hi, color=color, alpha=alpha, linewidth=0)


def render(builder, name: str, out: Path, *args, **kwargs) -> list[Path]:
    """Save the existing light/dark PNG pair; optionally export SVG and wider PNGs.

    RESEARCH_CHART_WIDTH_PX specifies raster width (default 2400).
    RESEARCH_CHART_SVG=1 enables vector export without changing the return value.
    """
    import os

    width_px = int(os.environ.get("RESEARCH_CHART_WIDTH_PX", "2400"))
    if not 800 <= width_px <= 7680:
        raise ValueError("RESEARCH_CHART_WIDTH_PX must be between 800 and 7680")
    vector = os.environ.get("RESEARCH_CHART_SVG", "0") == "1"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for mode, t in THEMES.items():
        with plt.rc_context(rc(t)):
            fig = builder(t, *args, **kwargs)
            try:
                _fit_figure_text(fig)
                path = out / f"{name}-{mode}.png"
                fig.savefig(path, dpi=width_px / fig.get_figwidth(), facecolor=t["surface"])
                paths.append(path)
                if vector:
                    fig.savefig(path.with_suffix(".svg"), facecolor=t["surface"])
            finally:
                plt.close(fig)
    return paths


def _fit_figure_text(fig):
    """Fit figure-level headings and notes to the canvas without moving data axes.

    Long lines are reduced only as necessary. Report text that cannot fit at
    the minimum size rather than silently clipping it.
    """
    import warnings

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for artist in fig.texts:
        if not artist.get_visible() or not artist.get_text():
            continue
        minimum = min(7.5, artist.get_fontsize())
        bounds = artist.get_window_extent(renderer)
        available = max(1.0, fig.bbox.x1 - bounds.x0 - 0.025 * fig.bbox.width)
        if bounds.width > available and artist.get_ha() == "left":
            artist.set_fontsize(max(minimum, artist.get_fontsize() * available / bounds.width))
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for artist in fig.texts:
        if not artist.get_visible() or not artist.get_text():
            continue
        bounds = artist.get_window_extent(renderer)
        if (bounds.x0 < -1 or bounds.y0 < -1 or bounds.x1 > fig.bbox.x1 + 1 or bounds.y1 > fig.bbox.y1 + 1):
            warnings.warn("Figure text exceeds canvas: " + artist.get_text()[:100], RuntimeWarning, stacklevel=2)


def percent_axis(ax, axis="y", decimals=0):
    fmt = plt.FuncFormatter(lambda v, _: f"{v:.{decimals}f}%")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def nice_limits(values, pad=0.08):
    v = np.asarray(values, dtype=float)
    lo, hi = np.nanmin(v), np.nanmax(v)
    span = hi - lo if hi > lo else 1.0
    return lo - pad * span, hi + pad * span


def label_offsets(ax, values, min_gap=13.0) -> list[float]:
    """Vertical offsets in points that keep end labels at least `min_gap` points apart (same order as `values`)."""
    fig = ax.figure
    fig.canvas.draw()
    y_pts = [ax.transData.transform((0, v))[1] * 72.0 / fig.dpi for v in values]
    order = np.argsort(y_pts)
    placed, offsets = [], [0.0] * len(values)
    for i in order:
        y = y_pts[i]
        if placed and y < placed[-1] + min_gap:
            y = placed[-1] + min_gap
        placed.append(y)
        offsets[i] = y - y_pts[i]
    return offsets


# --------------------------------------------------------------------------- notebooks

NOTEBOOK = THEMES["light"]
SERIES = NOTEBOOK["series"]            # categorical order; use distinct markers or line styles where needed
NEGATIVE = NOTEBOOK["negative"]        # losses, breaches and thresholds
MUTED = NOTEBOOK["muted"]              # context series drawn behind the ones that matter
ORDINAL = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#104281"]   # one hue, light to dark (validated, --ordinal)


def notebook_style(dpi: int = 110) -> None:
    """Matplotlib defaults for the notebooks, matching the README charts.

    - fixed categorical order, never cycled;
    - neo-grotesque sans type with a clear hierarchy: a bold headline (see `headline`), a lighter subtitle, panel
      titles and axis text in secondary ink;
    - solid hairline grid behind the marks, no top, right or left spine, no tick marks;
    - 1.5 pt lines, a thin surface-coloured edge on every bar and patch so that touching fills are separated by a
      gap rather than an outline;
    - frameless legends and constrained layout, so that legends placed outside the axes, for example with
      ``fig.legend(loc="outside lower center")``, and direct labels never overlap titles, labels or data.
    """
    import matplotlib as mpl

    params = rc(NOTEBOOK)
    params.update({
        "figure.dpi": dpi, "figure.constrained_layout.use": True,
        "figure.constrained_layout.h_pad": 0.06, "figure.constrained_layout.w_pad": 0.06,
        "figure.titlesize": 13, "figure.titleweight": "bold",
        "axes.titlesize": 10.5, "axes.titlelocation": "left", "axes.titlepad": 8, "axes.titlecolor": NOTEBOOK["ink2"],
        "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9,
        "legend.fontsize": 9, "legend.handlelength": 1.4, "legend.columnspacing": 1.6,
        "lines.linewidth": 1.5, "patch.force_edgecolor": True, "patch.edgecolor": NOTEBOOK["surface"],
        "patch.linewidth": 1.0,
    })
    mpl.rcParams.update(params)


def headline(ax, title: str, subtitle: str | None = None, key: list | None = None, key_cols: int | None = None) -> None:
    """Bold takeaway title and a lighter subtitle (what is plotted, in which units), left-aligned above `ax`.

    `key`, a list of labelled artists (lines, fills, bars), adds a colour key in one row (or in `key_cols` columns)
    between the subtitle and the plot, so that the chart reads title, subtitle, key, plot, source. All are artists
    of the axes, so constrained layout reserves room for them. Keep the subtitle to one line.
    """
    lift = 0.0
    if key:
        legend = ax.legend(handles=key, loc="lower left", bbox_to_anchor=(0, 1), ncol=key_cols or len(key), frameon=False,
                           borderaxespad=0.5, borderpad=0.0, handlelength=1.4, handletextpad=0.6, columnspacing=1.8,
                           fontsize=9)
        fig = ax.figure
        fig.canvas.draw()
        lift = legend.get_window_extent().height * 72.0 / fig.dpi + 0.5 * 9 + 6
    pad = 8.0 + lift
    if subtitle:
        ax.annotate(subtitle, (0, 1), xycoords="axes fraction", xytext=(0, 7 + lift), textcoords="offset points",
                    ha="left", va="bottom", fontsize=9.5, color=NOTEBOOK["ink2"], annotation_clip=False)
        pad = 7 + lift + 9.5 * 1.3 + 6
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=NOTEBOOK["ink"], pad=pad)


def figure_headline(fig, title: str) -> None:
    """Bold takeaway title over a multi-panel figure; the panel titles say what each panel shows."""
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, fontweight="bold", color=NOTEBOOK["ink"])


def label_ends(ax, series: dict, colors: dict, fmt=None, min_gap: float = 12.0, leader: bool = False) -> None:
    """Direct labels at the right end of line series.

    `series` maps a name to a pandas Series; each label is a dot with a surface ring on the last point and the name
    (and, with `fmt`, the last value) in neutral ink. Labels are spread vertically to at least `min_gap` points.
    With `leader`, labels sit a little further right, in the margin when the x axis ends at the last data point, and
    a hairline links each label that had to move to the end of its line.
    """
    names = list(series)
    ends = [(series[n].index[-1], float(series[n].iloc[-1])) for n in names]
    offsets = label_offsets(ax, [y for _, y in ends], min_gap=min_gap)
    dx = 16.0 if leader else 6.0
    for name, (x, y), dy in zip(names, ends, offsets):
        text = name if fmt is None else f"{name}  {fmt(y)}"
        if leader and abs(dy) >= 1.0:
            ax.annotate("", (x, y), xytext=(dx - 2, dy), textcoords="offset points", annotation_clip=False,
                        arrowprops={"arrowstyle": "-", "color": NOTEBOOK["muted"], "lw": 0.7, "shrinkA": 0, "shrinkB": 4.5})
        end_label(ax, NOTEBOOK, x, y, text, colors[name], dy=dy, dx=dx)


def label_bar_segments(ax, bars, values, fmt, min_value: float) -> None:
    """Value labels centred inside horizontal bar segments that are wide enough (`values` >= `min_value`), in
    white or ink according to the luminance of the fill; smaller segments are left to the legend and the table."""
    from matplotlib.colors import to_rgb

    for bar, value in zip(bars, values):
        if value < min_value:
            continue
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(bar.get_facecolor()))
        luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
        ink = NOTEBOOK["ink"] if luminance > 0.18 else "white"
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2, fmt(value), ha="center",
                va="center", fontsize=8, color=ink)


def ordinal_colors(n: int) -> list:
    """n colours along the validated blue ramp, light to dark, for ordered categories such as dates."""
    from matplotlib.colors import LinearSegmentedColormap

    cmap = LinearSegmentedColormap.from_list("ordinal", ORDINAL)
    return [cmap(v) for v in np.linspace(0.0, 1.0, n)]
