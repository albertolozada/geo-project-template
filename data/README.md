# Data

Raw data is **not** stored in this repository (size and licences). This folder is filled when you run the notebooks.

| File | How to get it | Licence |
|---|---|---|
| `example_layer.gpkg` | Downloaded automatically by `notebooks/01_analysis.ipynb` | Source licence |

Small sample files used for tests can go in `data/sample/`, which is versioned.

Light, preprocessed copies made by `src/cache.py` go in `data/cache/` (not versioned). Each `.parquet` file has a `.json` manifest with the source files, the parameters and the build date; delete the folder to rebuild everything.
