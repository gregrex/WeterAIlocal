# Copilot Instructions

## Test commands

Pytest can be run either directly or through `python -m pytest`.

```powershell
pytest -q
python -m pytest -q
pytest tests\test_pipeline.py -q
pytest tests\test_cli.py -q
python -m pytest tests\test_pipeline.py::test_run_demo_writes_summary_and_artifacts -q
```

## Project workflow

The repository is a small rabbit-disease image-classification pipeline centered on `rabbit_demo\contracts.py`, `rabbit_demo\pipeline.py`, `rabbit_demo\data_prep.py`, `rabbit_demo\training.py`, and `rabbit_demo\artifacts.py`. The top-level scripts are thin CLI wrappers:

- `audit_data.py` -> audits the raw source directory for invalid files and duplicate hashes
- `clean_data.py` -> writes a deduplicated cleaned dataset
- `demo.py` -> prepares data, trains the model, evaluates it, exports artifacts, and writes a JSON summary
- `predict.py` -> loads the exported model and manifest for inference

The end-to-end data flow spans multiple directories:

1. `01_surowe_z_bing\{category}` is the default raw source dataset.
2. `clean_source_data()` can produce `01_surowe_z_bing_cleaned\{category}` plus `cleaning_report.json`.
3. `prepare_demo_data()` writes the demo subset to `02_przefiltrowane_ai\{category}` and the train/validation/test splits to `03_gotowe_do_treningu\{split}\{category}`.
4. `run_demo()` trains a small CNN, evaluates production-readiness gates, and exports `rabbit_disease_demo.pt` or `.onnx` plus `model_manifest.json`, `metrics.json`, `classes.json`, and `demo_summary.json` under `04_wynik_eksportu`.

`run_demo()` does **not** call `clean_source_data()` first. If you want training to use the cleaned dataset, pass `source_dir_name="01_surowe_z_bing_cleaned"` in `DemoConfig` or `--source-dir 01_surowe_z_bing_cleaned` to `demo.py`.

## Key conventions

- The class taxonomy is fixed by the global `CATEGORIES` constant in `rabbit_demo\pipeline.py`. Directory names, model outputs, confusion matrices, and tests all depend on that exact set and ordering.
- Keep `rabbit_demo\contracts.py` as the source of truth for shared dataclasses and domain constants. Keep `rabbit_demo\pipeline.py` focused on public orchestration and compatibility wrappers. Keep dataset preparation in `rabbit_demo\data_prep.py`, model/training logic in `rabbit_demo\training.py`, and manifest schema/artifact validation/inference in `rabbit_demo\artifacts.py`.
- `DemoConfig` is the source of truth for all directory names, splits, thresholds, export format, and training hyperparameters. Reuse its properties like `source_root`, `clean_root`, `train_root`, `output_root`, and `split_root()` instead of rebuilding paths manually.
- `prepare_demo_data()` now fails early with explicit source-dataset validation before training if any category is missing or has too few unique valid images.
- `clean_source_data()` removes invalid images, deduplicates within a class by SHA-256 hash, and removes cross-category duplicates from **all** affected classes rather than picking a winner.
- `prepare_demo_data()` is intentionally destructive for generated folders: it clears the per-category clean/split targets before rewriting them, renames copied files sequentially, and expands the training split with deterministic PIL-based augmentation until `train_images_per_class` is reached.
- Export format `"auto"` prefers ONNX only when both `onnx` and `onnxruntime` are installed; otherwise it falls back to TorchScript. Manifest loading validates schema version, artifact path, file checksum, model version, dataset version, and format before inference.
- Tests create synthetic images with PIL inside `tmp_path`; they do not rely on the checked-in image folders. Preserve that pattern when extending coverage.
- Experimental notebooks live under `notebooks\` and should stay separated from the production CLI/library path.
