"""Tiled processing must give the same result as processing the whole raster."""

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage

from src.tiles import iter_windows, polygonize_tiled, process_tiled

WIDTH, HEIGHT, PIXEL = 1300, 1100, 30.0  # not a multiple of the tile size on purpose


@pytest.fixture(scope="module")
def classes(tmp_path_factory):
    """A land cover-like map: smooth random field cut into 4 classes, with NoData."""
    rng = np.random.default_rng(42)
    field = ndimage.gaussian_filter(rng.normal(size=(HEIGHT, WIDTH)), sigma=12)
    cuts = np.quantile(field, [0.25, 0.5, 0.75])
    data = (np.digitize(field, cuts) + 1).astype("uint8")
    data[:40, :60] = 0  # NoData corner
    path = tmp_path_factory.mktemp("tiles") / "classes.tif"
    profile = dict(driver="GTiff", width=WIDTH, height=HEIGHT, count=1, dtype="uint8",
                   crs="EPSG:32618", transform=from_origin(500_000, 450_000, PIXEL, PIXEL),
                   nodata=0)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data, 1)
    return path, data


def test_core_windows_cover_the_raster_once():
    seen = np.zeros((HEIGHT, WIDTH), int)
    for read, core in iter_windows(WIDTH, HEIGHT, tile=256, overlap=3):
        seen[core.row_off:core.row_off + core.height, core.col_off:core.col_off + core.width] += 1
        assert read.col_off <= core.col_off and read.row_off <= core.row_off
    assert (seen == 1).all()


def majority_5x5(a):
    return ndimage.median_filter(a, size=5, mode="nearest")


def test_filter_with_overlap_equals_whole_raster(classes, tmp_path):
    path, data = classes
    whole = majority_5x5(data)
    out = process_tiled(path, tmp_path / "f.tif", majority_5x5, tile=256, overlap=2)
    with rasterio.open(out) as src:
        tiled = src.read(1)
        assert src.transform == rasterio.open(path).transform
    assert np.array_equal(tiled, whole)


def test_filter_without_overlap_breaks_at_tile_edges(classes, tmp_path):
    path, data = classes
    out = process_tiled(path, tmp_path / "g.tif", majority_5x5, tile=256, overlap=0)
    with rasterio.open(out) as src:
        differ = int((src.read(1) != majority_5x5(data)).sum())
    assert differ > 0


def test_polygons_merge_across_tile_edges(classes):
    path, _ = classes
    whole = polygonize_tiled(path, tile=max(WIDTH, HEIGHT))
    tiled = polygonize_tiled(path, tile=256)
    assert len(tiled) == len(whole)
    a = whole.dissolve("value").area
    b = tiled.dissolve("value").area
    assert np.allclose(a.sort_index().values, b.sort_index().values)
    assert whole.union_all().symmetric_difference(tiled.union_all()).area < 1e-6
    assert 0 not in set(tiled["value"])
