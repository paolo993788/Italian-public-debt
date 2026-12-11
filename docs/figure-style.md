# Figure preparation

The figures in this repository follow a common publication style. The purpose is to make the numerical evidence readable without changing model assumptions, estimation procedures or results.

## Editorial conventions

- Use sentence case. State the statistic or the empirical finding; qualify conclusions by sample, model and uncertainty where relevant.
- Identify units, sample period and data source. Distinguish observed, fitted, projected and simulated values.
- Reserve red for losses, breaches or adverse scenarios. Use line styles or markers as well as colour where identification matters. The categorical palette is not a substitute for a colour-vision accessibility check.
- Use a zero baseline for magnitude comparisons in bar charts. Identify non-linear axes explicitly. Use a common scale for comparable panels.
- State the confidence level and definition of uncertainty bands. Identify in-sample and out-of-sample observations.
- Avoid promotional language, decorative icons, gradients and unsupported claims. Use British English consistently, except in established technical terms.

## Layout

The README figures share one layout, set by `compose()` in `figstyle.py`, so that every chart reads in the same order and from one left edge:

1. **Title**: the finding, as a sentence.
2. **Subtitle**: what is plotted, the unit and the perimeter.
3. **Colour key**: one row between the subtitle and the plot, never inside the plot or in a column beside it.
4. **Plot**: the y-axis labels start at the outer margin, and the x axis ends at the last data year (or the last projection year).
5. **Source and notes**, at the bottom left.

Lines carry direct labels at their last point (`direct_labels()`), set in a margin to the right of the plot and linked to their line by a hairline when they have to move apart. Bars carry their values, and the net change of a stacked bar is labelled beyond the end of the bar. Negative numbers use the typographic minus sign (−) and ranges of years an en dash (1996–99). Projections are dashed over a lightly shaded band. The colour key above the plot follows Datawrapper's practice, direct labels at line ends follow Our World in Data, and takeaway titles follow the FT Visual Vocabulary.

## Palette

The categorical palette has five hues in a fixed order, never cycled. Each mode has its own steps (revision 2, `THEMES` in `figstyle.py`):

| Slot | Light | Dark |
| --- | --- | --- |
| 1 blue | `#0a5f96` | `#4496d6` |
| 2 rust | `#b25722` | `#d97742` |
| 3 teal | `#00826f` | `#17ac9d` |
| 4 ochre | `#a2790d` | `#bc912b` |
| 5 plum | `#7f4b8c` | `#af76bd` |
| Residual (neutral) | `#8c96a0` | `#7d8590` |
| Surface | `#ffffff` | `#0d1117` |

Both modes pass the categorical checks of the data-visualisation palette validator used to choose them: OKLCH lightness within the band of the mode (0.43-0.78 in light mode, 0.48-0.70 in dark mode), chroma of at least 0.10, neighbours in the fixed order separated by an OKLab ΔE (×100) of at least 15 for normal vision and of at least 8 under simulated protanopia and deuteranopia (Machado, Oliveira and Fernandes, 2009), and contrast of at least 3:1 with the surface. The closest neighbours are ochre and teal in light mode (ΔE 10.3 under protanopia) and teal and rust in dark mode (ΔE 12.7 under deuteranopia). `tests/public_debt/test_publication_style.py` repeats these checks. The R notebook in `notebooks/r_crosschecks/` uses the same light steps and neutral inks in its `ggplot2` theme.

Revision 1 of the dark steps was too light and too grey for its band (lightness 0.76-0.83, chroma 0.08-0.11), which read as pastel on a dark page, and two light steps fell below the chroma floor. The dark surface is GitHub's dark canvas, so the charts do not show as a box on the page. In the README charts, residual items such as stock-flow adjustments use the neutral colour, as in IMF and European Commission debt decompositions; the notebooks keep the fifth hue for them.

## Export

The existing `readme_figures` command continues to produce the two PNG files expected by the README and existing tests. The default width is 2,400 pixels; the following environment variables are optional:

```powershell
$env:RESEARCH_CHART_WIDTH_PX = '3840'
$env:RESEARCH_CHART_SVG = '1'
```

For validation, run the generator with `--synthetic --out` pointing to a temporary directory. Never replace published official-data figures with synthetic figures. After checking the previews, regenerate using official data. Inspect legends, long labels and notes at GitHub display size; the automated fit check covers figure-level text only, not all overlapping axes artists.

## References

- Office for National Statistics, [Data visualisation guidance](https://service-manual.ons.gov.uk/data-visualisation/guidance).
- Office for National Statistics, [Using colours in charts](https://service-manual.ons.gov.uk/data-visualisation/colours/using-colours-in-charts).
- European Union, [Data visualisation guide](https://data.europa.eu/apps/data-visualisation-guide/).
- Financial Times Visual Journalism Team, [Visual Vocabulary](https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary).
- Datawrapper, [What to consider when creating line charts](https://www.datawrapper.de/blog/line-charts).
- Machado, G. M., Oliveira, M. M. and Fernandes, L. A. F. (2009), "A physiologically-based model for simulation of color vision deficiency", *IEEE Transactions on Visualization and Computer Graphics* 15(6), pp. 1291-1298.

These references inform editorial conventions; the palette and implementation are independent.

## Reproducing the figures

The published PNGs use the regular and bold DejaVu Sans faces bundled with Matplotlib. The generator writes a light and a dark PNG for each chart, both 2,400 pixels wide by default. The README selects the theme using the reader’s colour preference.

Run these commands from the repository root after installing the locked dependencies. The first command regenerates the publication variant using the available official inputs. The second creates a private preview from simulated inputs.

```bash
python -m public_debt.readme_figures
python -m public_debt.readme_figures --synthetic --out outputs/figures-synthetic
```

Set `RESEARCH_CHART_WIDTH_PX=3840` for a 4K raster export or `RESEARCH_CHART_SVG=1` to write SVGs as well. Use `--out` to keep these optional exports outside `docs/figures`. Live source data can be revised. The archived-input fingerprints in [`figures/source-sha256.txt`](figures/source-sha256.txt) identify the input files used for this rendering.
