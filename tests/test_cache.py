"""Caching and light layers: rebuilt only when needed, simplified without gaps or overlaps."""

import os
import time

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage

from src.cache import cached_layer, light_layer
from src.tiles import polygonize_tiled


@pytest.fixture(scope="module")
def regions(tmp_path_factory):
    """Land cover-like polygons with 30 m staircase edges, shared between neighbours."""
    rng = np.random.default_rng(3)
    field = ndimage.gaussian_filter(rng.normal(size=(400, 500)), sigma=10)
    data = (np.digitize(field, np.quantile(field, [0.33, 0.66])) + 1).astype("uint8")
    folder = tmp_path_factory.mktemp("cache")
    tif = folder / "classes.tif"
    with rasterio.open(tif, "w", driver="GTiff", width=500, height=400, count=1, dtype="uint8",
                       crs="EPSG:32618", transform=from_origin(500_000, 450_000, 30, 30)) as dst:
        dst.write(data, 1)
    gdf = polygonize_tiled(tif)
    gdf["name"] = [f"region {i}" for i in range(len(gdf))]
    gdf["notes"] = "long text that a map does not need " * 5
    path = folder / "regions.gpkg"
    gdf.to_file(path)
    return path, gdf


def test_cache_builds_once_and_rebuilds_on_change(regions, tmp_path):
    path, gdf = regions
    calls = []

    def build():
        calls.append(1)
        return gdf

    kw = dict(inputs=[path], cache_dir=tmp_path)
    cached_layer("regions", build, params={"tol": 30}, **kw)
    cached_layer("regions", build, params={"tol": 30}, **kw)
    assert len(calls) == 1
    cached_layer("regions", build, params={"tol": 60}, **kw)
    assert len(calls) == 2
    time.sleep(1.1)
    os.utime(path)  # the source file changed
    cached_layer("regions", build, params={"tol": 60}, **kw)
    assert len(calls) == 3
    assert len(list(tmp_path.glob("regions-*.json"))) == 3


def test_coverage_simplification_keeps_neighbours_together(regions):
    _, gdf = regions
    light, report = light_layer(gdf, ["value"], tolerance_m=60)
    assert list(light.columns) == ["value", "geometry"]
    assert report["vertices_after"] < 0.5 * report["vertices_before"]
    assert abs(report["area_change_pct"]) < 1.0
    union = light.union_all().area
    assert light.area.sum() == pytest.approx(union, rel=1e-9)        # no overlaps
    assert union == pytest.approx(gdf.union_all().area, rel=1e-9)     # no gaps


def test_polygon_by_polygon_simplification_opens_gaps(regions):
    _, gdf = regions
    light, _ = light_layer(gdf, ["value"], tolerance_m=60, coverage=False)
    overlap = light.area.sum() - light.union_all().area
    gap = gdf.union_all().area - light.union_all().area
    assert overlap > 0 or gap > 0
