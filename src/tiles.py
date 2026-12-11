"""Process large rasters tile by tile without changing the result.

Reading a whole national raster into memory is often impossible. These
helpers read it in windows (tiles) and keep each window's own transform, so
coordinates stay right. Two things change at tile edges if nothing is done:

- a neighbourhood filter (focal mean, majority, slope) needs pixels from the
  next tile; ``process_tiled`` reads each tile with a margin of ``overlap``
  pixels and writes back only the core, so the output equals the whole-raster
  result when ``overlap`` is at least the filter radius;
- a polygon that crosses a tile edge comes out in pieces; ``polygonize_tiled``
  keeps each piece inside its tile's core and then merges the pieces that touch.

Procesar rasteres grandes por ventanas sin cambiar el resultado: solape para
filtros de vecindad y fusion de poligonos cortados en los bordes.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.windows import Window
from rasterio.windows import transform as window_transform
from shapely.geometry import box, shape


def iter_windows(width: int, height: int, tile: int = 1024,
                 overlap: int = 0) -> Iterator[tuple[Window, Window]]:
    """Yield ``(read_window, core_window)`` pairs that cover the raster.

    ``core_window`` tiles the raster without gaps or overlaps. ``read_window``
    is the core grown by ``overlap`` pixels on every side, clipped to the
    raster, so a neighbourhood operation sees the pixels it needs.
    """
    if tile <= 0 or overlap < 0:
        raise ValueError("tile must be positive and overlap zero or positive")
    for row in range(0, height, tile):
        for col in range(0, width, tile):
            core = Window(col, row, min(tile, width - col), min(tile, height - row))
            c0, r0 = max(0, col - overlap), max(0, row - overlap)
            c1 = min(width, col + core.width + overlap)
            r1 = min(height, row + core.height + overlap)
            yield Window(c0, r0, c1 - c0, r1 - r0), core


def process_tiled(src_path: str | Path, dst_path: str | Path,
                  func: Callable[[np.ndarray], np.ndarray], *, band: int = 1,
                  tile: int = 1024, overlap: int = 0, dtype: str | None = None) -> Path:
    """Apply ``func`` to one band tile by tile and write the result.

    ``func`` receives the tile with its margin and must return an array of the
    same shape (a filter, a reclassification, a slope calculation...). Only
    the core of each tile is written. Use ``overlap`` >= the radius of the
    neighbourhood that ``func`` looks at; 0 is enough for pixel-by-pixel work.
    """
    dst_path = Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(src_path) as src:
        profile = src.profile.copy()
        profile.update(count=1, dtype=dtype or src.dtypes[band - 1],
                       tiled=True, blockxsize=256, blockysize=256, compress="deflate")
        with rasterio.open(dst_path, "w", **profile) as dst:
            for read, core in iter_windows(src.width, src.height, tile, overlap):
                data = src.read(band, window=read)
                out = np.asarray(func(data))
                if out.shape != data.shape:
                    raise ValueError("func must return an array of the same shape")
                r = core.row_off - read.row_off
                c = core.col_off - read.col_off
                dst.write(out[r:r + core.height, c:c + core.width].astype(profile["dtype"]),
                          1, window=core)
    return dst_path


def polygonize_tiled(src_path: str | Path, *, band: int = 1, tile: int = 1024,
                     keep: Callable[[np.ndarray], np.ndarray] | None = None,
                     connectivity: int = 4) -> gpd.GeoDataFrame:
    """Vectorise a categorical raster tile by tile and merge pieces across edges.

    ``keep`` takes the tile values and returns a boolean mask of the pixels to
    vectorise (default: every pixel that is not NoData). Returns one polygon per
    connected region with its ``value``, in the raster CRS. Use the default
    ``connectivity=4``: with 8, regions joined only through a pixel corner come
    out as separate polygons.
    """
    pieces, values = [], []
    with rasterio.open(src_path) as src:
        nodata = src.nodatavals[band - 1]
        for _, core in iter_windows(src.width, src.height, tile, 0):
            data = src.read(band, window=core)
            mask = keep(data) if keep is not None else (
                np.ones(data.shape, bool) if nodata is None else data != nodata)
            tf = window_transform(core, src.transform)
            for geom, value in shapes(data, mask=mask, transform=tf, connectivity=connectivity):
                pieces.append(shape(geom))
                values.append(value)
        crs = src.crs
    gdf = gpd.GeoDataFrame({"value": values}, geometry=pieces, crs=crs)
    if gdf.empty:
        return gdf
    # Pieces of one region share an edge on the tile line: dissolving by value
    # joins them, and exploding splits regions that only touch at a corner.
    merged = gdf.dissolve(by="value", as_index=False).explode(index_parts=False)
    return merged.reset_index(drop=True)


def tile_grid(src_path: str | Path, tile: int = 1024) -> gpd.GeoDataFrame:
    """The core tiles as polygons, to map how a raster will be processed."""
    with rasterio.open(src_path) as src:
        rows = []
        for _, core in iter_windows(src.width, src.height, tile, 0):
            left, bottom, right, top = rasterio.windows.bounds(core, src.transform)
            rows.append({"row": int(core.row_off), "col": int(core.col_off),
                         "geometry": box(left, bottom, right, top)})
        return gpd.GeoDataFrame(rows, crs=src.crs)
