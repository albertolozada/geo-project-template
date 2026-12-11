"""Prepare heavy source layers once and reuse the light version.

Maps, animations and figures rarely need every attribute and every vertex of
the source data. ``light_layer`` keeps the columns that matter and simplifies
the geometry in metres without opening gaps or overlaps between neighbours;
``cached_layer`` saves the result as GeoParquet next to a manifest, and reuses
it until the inputs or the parameters change.

Preprocesar y cachear los datos fuente: menos atributos, geometrias
simplificadas sin huecos ni solapes, y reutilizacion mientras nada cambie.
"""

from __future__ import annotations

import hashlib
import json
import warnings
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import shapely

from .geo_checks import to_metric


def _fingerprint(path: Path) -> dict:
    """Size, modification time and a hash of the first and last MB of a file."""
    stat = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        digest.update(stream.read(1 << 20))
        if stat.st_size > 2 << 20:
            stream.seek(-(1 << 20), 2)
            digest.update(stream.read(1 << 20))
    return {"path": str(path), "bytes": stat.st_size, "mtime": int(stat.st_mtime),
            "sha256_ends": digest.hexdigest()[:16]}


def source_key(inputs: Iterable[str | Path], params: dict) -> tuple[str, dict]:
    """A short key that changes when an input file or a parameter changes."""
    files = [_fingerprint(Path(p)) for p in inputs]
    payload = json.dumps({"inputs": files, "params": params}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:12], {"inputs": files, "params": params}


def cached_layer(name: str, build: Callable[[], gpd.GeoDataFrame], *,
                 inputs: Iterable[str | Path] = (), params: dict | None = None,
                 cache_dir: str | Path = "data/cache") -> gpd.GeoDataFrame:
    """Return the cached layer ``name`` or build it and cache it.

    The cache file is ``<cache_dir>/<name>-<key>.parquet``, where the key comes
    from the input files and ``params``. A ``.json`` manifest next to it records
    the inputs, the parameters, the number of features and when it was built.
    Old versions of the same layer are left in place; delete them by hand.
    """
    params = params or {}
    inputs = list(inputs)
    key, described = source_key(inputs, params)
    cache_dir = Path(cache_dir)
    target = cache_dir / f"{name}-{key}.parquet"
    if target.exists():
        return gpd.read_parquet(target)
    gdf = build()
    cache_dir.mkdir(parents=True, exist_ok=True)
    gdf.to_parquet(target)
    manifest = {**described, "name": name, "key": key, "features": len(gdf),
                "crs": gdf.crs.to_string() if gdf.crs else None,
                "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    target.with_suffix(".json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return gdf


def vertex_count(gdf: gpd.GeoDataFrame) -> int:
    return int(shapely.get_num_coordinates(gdf.geometry.values).sum())


def light_layer(gdf: gpd.GeoDataFrame, columns: Iterable[str] = (), *,
                tolerance_m: float = 0.0, crs: str | int | None = None,
                coverage: bool = True) -> tuple[gpd.GeoDataFrame, dict]:
    """Keep ``columns`` and simplify the geometry by ``tolerance_m`` metres.

    The layer is reprojected to a metric CRS first (``crs``, or the local UTM
    zone), so the tolerance means the same everywhere. With ``coverage=True``
    neighbouring polygons are simplified together and keep sharing their edges,
    so no gaps or overlaps appear; use it for strata, municipalities, land cover.
    Returns the light layer and a report: features, vertices before and after,
    and the change in total area (%).
    """
    columns = list(columns)
    missing = set(columns) - set(gdf.columns)
    if missing:
        raise KeyError(f"Columns not found: {sorted(missing)}")
    metric = to_metric(gdf, crs)[columns + [gdf.geometry.name]]
    before_vertices = vertex_count(metric)
    before_area = metric.area.sum()
    out = metric.copy()
    if tolerance_m > 0:
        if coverage and hasattr(shapely, "coverage_simplify"):
            out = out.set_geometry(shapely.coverage_simplify(out.geometry.values, tolerance_m))
        else:
            if coverage:
                warnings.warn("shapely >= 2.1 is needed for coverage simplification; "
                              "simplifying each polygon on its own", stacklevel=2)
            out = out.set_geometry(out.geometry.simplify(tolerance_m, preserve_topology=True))
    out = out[~out.geometry.is_empty]
    report = {
        "features": len(out),
        "vertices_before": before_vertices,
        "vertices_after": vertex_count(out),
        "area_change_pct": round(float(100 * (out.area.sum() - before_area) / before_area), 4)
        if before_area else 0.0,
        "tolerance_m": tolerance_m,
        "crs": out.crs.to_string(),
    }
    return out, report
