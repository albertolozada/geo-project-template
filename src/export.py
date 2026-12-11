"""Save figures at the resolution their destination needs.

DPI only means something together with a physical size: the same 1800 px
image is 300 DPI at 152 mm wide or 150 DPI at 305 mm. Draw the figure at its
final width with ``figsize`` and save it with ``save_figure``.

Guardar figuras con la resolucion que pide su destino (ver docs/export.md).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

MM_PER_INCH = 25.4

# Raster resolution by destination. Vector output (PDF, SVG) keeps lines and
# text sharp at any zoom; the DPI then only applies to embedded rasters.
DPI = {
    "print": 300,   # printed documents and journals (photos, maps, colour figures)
    "report": 200,  # PDF reports mostly read on screen, sometimes printed
    "web": 110,     # README, website, slides
    "email": 96,    # quick previews and messages, smallest files
}

# Common widths for figures in a document (mm). Journal single and double
# column widths follow Elsevier's artwork sizing guide.
WIDTH_MM = {
    "single_column": 90,
    "one_and_half_column": 140,
    "double_column": 190,
    "a4_text_width": 174,  # A4 with 18 mm margins, as in src/report.py
}


def pixels(width_mm: float, use: str = "print") -> int:
    """Pixels across a figure of ``width_mm`` exported for ``use``."""
    return round(width_mm / MM_PER_INCH * DPI[use])


def figsize(width_mm: float | str, aspect: float = 9 / 16) -> tuple[float, float]:
    """Figure size in inches for a final width in mm (or a key of ``WIDTH_MM``).

    Draw the figure at this size from the start, so a 9 pt label is 9 pt on
    paper and the layout is not squeezed when the figure is placed.
    """
    width = WIDTH_MM[width_mm] if isinstance(width_mm, str) else float(width_mm)
    inches = width / MM_PER_INCH
    return inches, inches * aspect


def save_figure(fig: plt.Figure, path: str | Path, use: str = "web", **kwargs) -> Path:
    """Save ``fig`` at the DPI of its destination ("print", "report", "web", "email").

    Extra keyword arguments go to ``fig.savefig``.
    """
    if use not in DPI:
        raise ValueError(f"use must be one of {sorted(DPI)}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kwargs.setdefault("facecolor", "white")
    fig.savefig(path, dpi=DPI[use], **kwargs)
    return path
