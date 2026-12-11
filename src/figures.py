"""One figure per stratum or period, always with the same layout.

Each sheet has a header, a map of the unit next to its neighbours with a
locator inset, a small table of key figures and a chart of the value over
the periods. Colour and axis limits are shared by all sheets, so two sheets
can be compared side by side without reading the numbers twice.

Una figura por estrato o periodo, siempre con la misma maquetacion y con
escalas compartidas para que las figuras sean comparables entre si.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib_scalebar.scalebar import ScaleBar

from .export import figsize, save_figure
from .geo_checks import area_ha
from .maps import _add_north_arrow, _to_projected


@dataclass
class SheetStyle:
    """Everything that should look the same on every sheet."""

    figsize: tuple[float, float] = (12, 6.75)  # 16:9
    dpi: int = 150
    accent: str = "#2f7d4f"        # the unit of the sheet
    others: str = "#d9ddd6"        # the other units
    edge: str = "#ffffff"
    reference: str = "#8a948e"     # median of all units in the chart
    text: str = "#1f2a24"
    muted: str = "#5b6660"
    title_size: float = 17
    font_size: float = 10
    number_format: str = "{:,.1f}"
    extra: dict = field(default_factory=dict)


def _slug(value) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", str(value)).strip("_") or "unit"


def shared_limits(values: pd.DataFrame, value_col: str = "value") -> tuple[float, float]:
    """Y limits used by every sheet: from 0 (or the minimum, if negative) to the maximum plus 10 %."""
    low = min(0.0, float(values[value_col].min()))
    high = float(values[value_col].max())
    pad = (high - low) * 0.10 or 1.0
    return low, high + pad


def unit_sheet(
    units: gpd.GeoDataFrame,
    key: str,
    unit_id,
    values: pd.DataFrame,
    *,
    title: str,
    value_label: str,
    source: str,
    ylim: tuple[float, float] | None = None,
    period_col: str = "period",
    value_col: str = "value",
    style: SheetStyle | None = None,
):
    """Draw the sheet of one unit and return the figure.

    Parameters
    ----------
    units : GeoDataFrame
        All units (strata, municipalities, plots...) with a defined CRS.
        Geographic layers are reprojected to their local UTM zone.
    key : str
        Column of ``units`` and ``values`` that identifies each unit.
    unit_id :
        The unit drawn on this sheet.
    values : DataFrame
        Long table with one row per unit and period: ``key``, ``period_col``,
        ``value_col``.
    title, value_label, source : str
        Sheet title (the unit name is added), label of the value with its unit
        (e.g. "Forest loss (ha)") and data source printed in the footer.
    ylim : (low, high), optional
        Chart limits. Pass the same limits to every sheet (``make_sheets``
        does it) so the charts are comparable.
    """
    style = style or SheetStyle()
    data = _to_projected(units)
    if unit_id not in set(data[key]):
        raise KeyError(f"{unit_id!r} is not in column {key!r}.")
    data = data.assign(_area_ha=area_ha(data))
    unit = data[data[key] == unit_id]
    series = (values[values[key] == unit_id]
              .sort_values(period_col)[[period_col, value_col]])
    median = values.groupby(period_col)[value_col].median().sort_index()
    if ylim is None:
        ylim = shared_limits(values, value_col)

    plt.rcParams.update({"font.size": style.font_size})
    fig = plt.figure(figsize=style.figsize, facecolor="white")
    grid = fig.add_gridspec(3, 2, width_ratios=[1.15, 1], height_ratios=[0.14, 0.38, 0.48],
                            left=0.04, right=0.97, top=0.97, bottom=0.08, wspace=0.12, hspace=0.25)

    # Header
    head = fig.add_subplot(grid[0, :])
    head.set_axis_off()
    head.text(0, 0.75, f"{title}: {unit_id}", fontsize=style.title_size, fontweight="bold",
              color=style.text, va="center")
    head.text(0, 0.15, value_label, fontsize=style.font_size + 1, color=style.muted, va="center")

    # Map: the unit and its neighbours, framed on the unit with a margin
    ax_map = fig.add_subplot(grid[1:, 0])
    data.plot(ax=ax_map, color=style.others, edgecolor=style.edge, linewidth=0.6)
    unit.plot(ax=ax_map, color=style.accent, edgecolor=style.text, linewidth=1.0)
    xmin, ymin, xmax, ymax = unit.total_bounds
    side = max(xmax - xmin, ymax - ymin) * 2.0
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    ax_map.set_xlim(cx - side / 2, cx + side / 2)
    ax_map.set_ylim(cy - side / 2, cy + side / 2)
    ax_map.set_axis_off()
    ax_map.add_artist(ScaleBar(1, units="m", location="lower left", box_alpha=0.8))
    _add_north_arrow(ax_map, x=0.06, y=0.88, size=0.06)

    # Locator inset: the whole area, unit in the accent colour
    inset = ax_map.inset_axes([0.74, 0.72, 0.26, 0.26])
    inset.set_facecolor("white")
    data.plot(ax=inset, color=style.others, edgecolor="none")
    unit.plot(ax=inset, color=style.accent, edgecolor="none")
    inset.set_xticks([])
    inset.set_yticks([])
    inset.set_xlabel("")
    inset.set_ylabel("")
    for spine in inset.spines.values():
        spine.set_edgecolor(style.muted)
        spine.set_linewidth(0.6)

    # Key figures
    ax_tab = fig.add_subplot(grid[1, 1])
    ax_tab.set_axis_off()
    fmt = style.number_format.format
    periods = series[period_col].tolist()
    first, last = series[value_col].iloc[0], series[value_col].iloc[-1]
    total = series[value_col].sum()
    rank_table = values.groupby(key)[value_col].sum().rank(ascending=False, method="min")
    rows = [
        ("Area", f"{fmt(unit['_area_ha'].sum())} ha"),
        (f"{value_label}, {periods[0]}", fmt(first)),
        (f"{value_label}, {periods[-1]}", fmt(last)),
        (f"Total {periods[0]}-{periods[-1]}", fmt(total)),
        ("Rank by total", f"{int(rank_table[unit_id])} of {len(rank_table)}"),
    ]
    for i, (label, value) in enumerate(rows):
        y = 0.92 - i * 0.2
        ax_tab.text(0.0, y, label, color=style.muted, va="center", transform=ax_tab.transAxes)
        ax_tab.text(1.0, y, value, color=style.text, fontweight="bold", ha="right", va="center",
                    transform=ax_tab.transAxes)
        ax_tab.plot([0, 1], [y - 0.1, y - 0.1], color=style.others, linewidth=0.8,
                    transform=ax_tab.transAxes)

    # Chart: the unit over the periods, against the median of all units
    ax_ch = fig.add_subplot(grid[2, 1])
    ax_ch.bar(series[period_col].astype(str), series[value_col], color=style.accent, width=0.65,
              label=str(unit_id))
    ax_ch.plot(median.index.astype(str), median.values, color=style.reference, linestyle="--",
               marker="o", markersize=3, linewidth=1.2, label="Median of all units")
    ax_ch.set_ylim(*ylim)
    ax_ch.spines[["top", "right"]].set_visible(False)
    ax_ch.tick_params(colors=style.muted)
    ax_ch.legend(frameon=False, loc="upper left", fontsize=style.font_size - 1)

    epsg = data.crs.to_epsg()
    crs = f"EPSG:{epsg}" if epsg else data.crs.name
    fig.text(0.04, 0.025, f"Source: {source}. Areas in {crs}.", fontsize=style.font_size - 2,
             color=style.muted)
    return fig


def make_sheets(
    units: gpd.GeoDataFrame,
    key: str,
    values: pd.DataFrame,
    out_dir: str | Path,
    *,
    title: str,
    value_label: str,
    source: str,
    period_col: str = "period",
    value_col: str = "value",
    style: SheetStyle | None = None,
    use: str | None = None,
    width_mm: float | str | None = None,
) -> list[Path]:
    """Write one PNG per unit, all with the same layout and shared limits.

    ``width_mm`` (mm or a key of ``src.export.WIDTH_MM``) draws the sheets at
    their final width, with fonts scaled down to no less than 7 pt, and ``use``
    saves them at the DPI of their destination (``src.export.DPI``). Without
    them, ``style.figsize`` and ``style.dpi`` are used.
    Returns the list of files written, in the order of ``units``.
    """
    style = style or SheetStyle()
    if width_mm is not None:
        size = figsize(width_mm, aspect=style.figsize[1] / style.figsize[0])
        scale = size[0] / style.figsize[0]
        style = replace(style, figsize=size,
                        font_size=max(7.0, round(style.font_size * scale, 1)),
                        title_size=max(9.0, round(style.title_size * scale, 1)))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    missing = set(units[key]) - set(values[key])
    if missing:
        raise ValueError(f"No values for: {sorted(missing)}")
    ylim = shared_limits(values, value_col)
    written = []
    for unit_id in units[key]:
        fig = unit_sheet(units, key, unit_id, values, title=title, value_label=value_label,
                         source=source, ylim=ylim, period_col=period_col,
                         value_col=value_col, style=style)
        path = out_dir / f"sheet_{_slug(unit_id)}.png"
        if use:
            save_figure(fig, path, use=use)
        else:
            fig.savefig(path, dpi=style.dpi, facecolor="white")
        plt.close(fig)
        written.append(path)
    return written
