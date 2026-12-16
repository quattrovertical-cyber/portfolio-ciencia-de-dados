# Keep generated artifacts local and version the workflow

The repository versions the scripts, specifications, tests, configurations, and compact result reports required to reproduce the work. Large generated artifacts—raw data, datasets, trained weights, prediction files, and execution logs—remain in an ignored local `artifacts/` area, so the project stays reviewable without losing reproducibility of the workflow.
