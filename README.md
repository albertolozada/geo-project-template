# Geo Project Template

<!--
How to use this template:
1. Click "Use this template" > "Create a new repository" on GitHub.
2. Replace the title above with the project title, every UPPERCASE placeholder, and "geo-project-template" with the new repository name (Colab badge, "Reproduce it" section and the REPO variable in notebooks/01_analysis.ipynb).
3. Replace outputs/maps/preview.png with the main map of the project (src/maps.py > plot_aoi_map). When the project has several strata or periods, make one figure per unit with src/figures.py > make_sheets, so every figure has the same layout and the same scales.
4. Keep the standard sections of every portfolio README:
   - one bold sentence that gives the answer, not the topic;
   - "How it works": a Mermaid diagram of the real pipeline (GitHub renders it);
   - "Demo": a short GIF (under 10 s and 5 MB) of the tool running or of the result changing over time; remove the section if neither exists;
   - "Results" with a "How well it works" table that shows the misses, not only the hits;
   - "Limitations and data quality" with the CRS used and what is known to be missing.
5. Delete this comment block and the "Template toolkit" section at the end.
-->

![Main result](outputs/maps/preview.png)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/albertolozada/geo-project-template/blob/main/notebooks/01_analysis.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Template for reproducible remote sensing and GIS projects: CRS checks, location map, Colab-ready notebook and a standard README.**

## Question

What does this project try to answer, and why does it matter for carbon projects or forest monitoring?

## How it works

```mermaid
flowchart LR
    A[Public data<br/>boundary, imagery, tables] --> B[CRS check<br/>every layer]
    B --> C[Reproject to a<br/>metric or equal-area CRS]
    C --> D[Analysis]
    D --> E[Validation against<br/>an independent source]
    E --> F[Maps, tables<br/>and this README]
```

## Demo

<!-- ![Demo](outputs/maps/demo.gif) -->

A short animation (`outputs/maps/demo.gif`) of the tool running or of the result over time. Delete this section if the project has neither.

## Study area

- **Location:** country, region
- **Extent:** bounding box or source of the boundary
- **Area:** hectares, computed in EPSG:XXXX

## Data

| Dataset | Source | Licence | Original CRS | Period |
|---|---|---|---|---|
| Example: Global Forest Change | Hansen et al. / UMD | CC BY 4.0 | EPSG:4326 | 2001-2024 |

Raw data is not stored in this repository. `notebooks/01_analysis.ipynb` downloads it or explains how to get it (see [`data/README.md`](data/README.md)).

**Basemaps.** `plot_aoi_map()` in `src/maps.py` draws the area over web tiles that need no API key, and prints the attribution on the map. Do not remove it.

| Preset | Provider | Terms |
|---|---|---|
| `satellite` | Esri World Imagery | Esri terms of use; keep the on-map attribution |
| `light` | Esri World Light Gray Canvas | Esri terms of use; keep the on-map attribution |
| `osm` | OpenStreetMap standard tiles | OSM Tile Usage Policy: light use only, no bulk download |

## Method

1. Load the layers and **check the CRS of every layer**.
2. Reproject to a metric or equal-area CRS (state which one and why).
3. Analysis steps.
4. Validation: how the result was checked.

## Results

Main numbers, the main map and a short interpretation.

**How well it works.** Compare the result with an independent reference and report the misses as well as the hits.

| Check | Reference | Agreement | Misses |
|---|---|---|---|
| Example: area of the boundary | Official register | 99.9 % | 130 ha more than declared |

## Limitations and data quality

- **CRS used for areas and distances:** EPSG:XXXX
- **Completeness:** how many features had missing or invalid values
- **Known gaps:** cloud cover, missing dates, resolution, etc.

## Reproduce it

**In your browser:** click the "Open in Colab" badge above.

**On your computer:**

```bash
git clone https://github.com/albertolozada/geo-project-template.git
cd geo-project-template
conda env create -f environment.yml
conda activate geo-project
jupyter lab notebooks/01_analysis.ipynb
```

To draw only the location map, without Jupyter: `python examples/make_location_map.py` (writes `outputs/maps/location_map_satellite.png` and `location_map_light.png`; downloaded tiles are kept in `.tile_cache/`).

## Repository structure

```
├── data/            raw and processed data (not versioned, see data/README.md)
├── examples/        small scripts that run without Jupyter (location map, figure sheets, report)
├── notebooks/       analysis notebooks, numbered in execution order
├── docs/            template guides (export resolution) and example images
├── outputs/maps/    maps and figures used in this README
├── src/             reusable functions (CRS checks, location map, figure sheets, PDF report, export, tiles, cache)
├── tests/           checks of the reusable functions (pytest)
└── environment.yml  Python environment
```

## Author

**Alberto Lozada Silva**, forestry engineer and carbon project auditor.
Portfolio: [albertolozada.github.io](https://albertolozada.github.io) · [LinkedIn](https://www.linkedin.com/in/alberto-lozada-silva/)

## Licence

Code under the [MIT License](LICENSE). Data keeps the licence of its original source.

## Template toolkit

Functions in `src/` that every project made from this template can reuse.

| Module | Function | What it does |
|---|---|---|
| `geo_checks.py` | `check_crs`, `to_metric`, `area_ha` | Describe the CRS and geometry problems of a layer, reproject to a metric CRS, and refuse to measure areas in degrees |
| `maps.py` | `plot_aoi_map` | Location map over a web basemap with scale bar, north arrow, CRS and attribution |
| `figures.py` | `make_sheets`, `unit_sheet` | One figure per stratum or period with a fixed layout: map with locator, key figures and the value over the periods against the median of all units |
| `report.py` | `build_report` | PDF report from a list of blocks (heading, text, figure, table, page break) with the same header, footer, fonts and "Page X of Y" numbering in every project; table rows can be highlighted, for example those that failed a check |
| `export.py` | `figsize`, `save_figure`, `pixels` | Draw a figure at its final width in mm and save it at the DPI of its destination (print 300, report 200, web 110, email 96), so labels keep their size on paper; see [docs/export.md](docs/export.md) |
| `tiles.py` | `process_tiled`, `polygonize_tiled`, `iter_windows`, `tile_grid` | Process a raster too big for memory window by window, keeping each window's transform: a margin of `overlap` pixels for neighbourhood filters, and polygons cut at tile edges merged back |
| `cache.py` | `light_layer`, `cached_layer` | Keep only the columns a map needs and simplify geometry in metres without opening gaps or overlaps between neighbours; save the result as GeoParquet with a manifest and reuse it until an input file or a parameter changes |

`make_sheets` gives every sheet the same chart limits and the same colours, so two sheets can be compared side by side. `python examples/make_sheets.py` writes six demo sheets to `outputs/figures/`:

![Example sheet](docs/img/sheet_example.png)

`python examples/make_report.py` builds `outputs/reports/example_report.pdf` from the same demo data: a table of declared vs. mapped areas with the rows to review highlighted, followed by the sheet of each stratum. The style (page size, margins, colours, fonts, author in the PDF metadata) lives in `ReportStyle`, so every report of the portfolio looks the same.

![First page of the example report](docs/img/report_example.png)

`tests/test_tiles.py` checks that tiling does not change the result, on a 1300 x 1100 synthetic class map cut into 30 tiles of 256 pixels:

| Check | Whole raster | Tiled |
|---|---|---|
| 5 x 5 majority filter, no overlap | reference | 599 pixels differ along the tile edges |
| Same filter, overlap of 1 pixel | reference | 104 pixels differ |
| Same filter, overlap of 2 pixels (the filter radius) | reference | identical |
| Polygons by class | 494 | 916 pieces before merging, 494 after, same area per class |

`tests/test_cache.py` simplifies 81 land cover polygons (18,000 ha, 30 m staircase edges) with a 60 m tolerance:

| Method | Vertices | Area change | Overlaps | Gaps | File |
|---|---|---|---|---|---|
| Source layer, all columns | 18,915 | | | | 448 KB GeoPackage |
| `light_layer`, coverage simplification | 3,445 | 0.00 % | 0 ha | 0 ha | 29 KB GeoParquet |
| Each polygon simplified on its own | 2,064 | +0.10 % | 178.7 ha | 160.5 ha | |

The cache is rebuilt only when an input file or a parameter changes, which the same test checks.

Run the checks with `python -m pytest tests`.

