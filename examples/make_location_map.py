"""Example: location map for the README, without opening Jupyter.

Run from the repository root:
    python examples/make_location_map.py

The AOI below is a made-up polygon used only as a demo. Replace it with
your own layer, e.g. gpd.read_file("data/aoi.gpkg").

Ejemplo: mapa de localizacion para el README sin abrir Jupyter. El AOI es
un poligono inventado; sustituyelo por tu capa.
"""

import sys
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.maps import plot_aoi_map  # noqa: E402

aoi = gpd.GeoDataFrame(
    {"name": ["Demo AOI"]},
    geometry=[Polygon([
        (-73.62, 4.02), (-73.55, 4.05), (-73.50, 4.01),
        (-73.52, 3.95), (-73.60, 3.94),
    ])],
    crs="EPSG:4326",
)

out_dir = ROOT / "outputs" / "maps"
out_dir.mkdir(parents=True, exist_ok=True)

for basemap in ("satellite", "light"):
    out_png = out_dir / f"location_map_{basemap}.png"
    plot_aoi_map(
        aoi,
        out_png=out_png,
        basemap=basemap,
        title="Study area",
        cache_dir=ROOT / ".tile_cache",  # tiles are reused on the next run
    )
    print(f"Saved {out_png.relative_to(ROOT)}")
