# Exporting figures: resolution by destination

A figure needs two numbers to be sharp where it ends up: its physical width
and its resolution. DPI alone says nothing: a 1370 px image is 200 DPI at
174 mm but only 100 DPI at 348 mm. `src/export.py` handles both: draw the
figure at its final width with `figsize`, then save it with `save_figure`.

```python
import matplotlib.pyplot as plt
from src.export import figsize, save_figure

fig, ax = plt.subplots(figsize=figsize("single_column", aspect=0.75))
...
save_figure(fig, "outputs/figures/loss.png", use="print")
```

`make_sheets` does the same with `use` and `width_mm`, and scales its fonts down to no less than 7 pt:

```python
make_sheets(strata, "stratum", values, "outputs/figures", title=..., value_label=..., source=...,
            use="report", width_mm="a4_text_width")
```

## Presets

| `use` | DPI | When | Notes |
|---|---|---|---|
| `print` | 300 | Printed documents, journals, posters seen up close | Minimum asked for photographs and colour figures by publishers such as Elsevier |
| `report` | 200 | PDF reports read on screen and printed now and then | Sharp on paper at A4 text width, files about 40 % lighter than `print` |
| `web` | 110 | README, website, slides | Enough for a screen; GitHub and browsers scale the image anyway |
| `email` | 96 | Quick previews in messages | Smallest files |

Widths in `WIDTH_MM`: single column 90 mm, one and a half columns 140 mm and double column 190 mm (Elsevier's artwork sizing guide), and the A4 text width of `src/report.py`, 174 mm.

## Measured on the example sheet

The sheet of stratum S5 from the examples, drawn at 174 mm wide:

| Preset | Pixels | PNG size |
|---|---|---|
| `print` (300 DPI) | 2055 x 1156 | 117 KB |
| `report` (200 DPI) | 1370 x 770 | 71 KB |
| `web` (110 DPI) | 753 x 423 | 35 KB |
| `email` (96 DPI) | 657 x 369 | 29 KB |
| Vector PDF | any zoom | 26 KB |

Flat-colour figures like this one compress well; a map over satellite imagery grows much faster with DPI, roughly with the number of pixels (2.25 times from 200 to 300 DPI).

## Rules of thumb

- Draw the figure at its final width, not bigger: fonts are in points, so a figure drawn at 12 inches and shrunk to 90 mm on paper ends up with 3 pt labels. Resizing a finished figure does not help either, because the text keeps its size and the layout gets squeezed.
- Keep text at 7 pt or more at the final size; Elsevier uses 7 pt for normal lettering.
- Prefer vector output (PDF or SVG) for maps of lines and polygons, charts and diagrams. They stay sharp at any zoom and are often the smallest file. Rasters inside them (a basemap, an NDVI layer) still follow the DPI.
- Line art (thin lines only, no shading) needs much more than 300 DPI when it has to be a raster; Elsevier asks for 1000 DPI. Export it as vector instead.
- For a PDF report, embed figures saved with `use="report"` at the width they will occupy on the page; going higher only makes the PDF heavier.
- For the README and the website, `web` is enough; keep animations under 5 MB.

Sources: Elsevier, [Artwork types](https://www.elsevier.com/about/policies-and-standards/author/artwork-and-media-instructions/artwork-types) and [Artwork sizing](https://www.elsevier.com/authors/policies-and-guidelines/artwork-and-media-instructions/artwork-sizing).
