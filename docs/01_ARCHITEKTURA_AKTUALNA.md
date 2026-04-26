# Aktualna architektura

## Obraz wysokopoziomowy

Projekt sklada sie z biblioteki `rabbit_demo` i czterech skryptow CLI. Cale przetwarzanie przebiega lokalnie na systemie plikow.

## Przeplyw danych

1. `audit_data.py` wywoluje `audit_source_data()` dla katalogu zrodlowego.
2. `clean_data.py` wywoluje `clean_source_data()`, tworzy katalog oczyszczony i raport JSON.
3. `demo.py` buduje `DemoConfig`, przygotowuje dane treningowe, trenuje model, liczy metryki, ocenia gotowosc produkcyjna i eksportuje artefakty.
4. `predict.py` odczytuje `model_manifest.json`, laduje wyeksportowany model i wykonuje inferencje na pojedynczym obrazie.

## Katalogi danych

- `01_surowe_z_bing\{kategoria}` - surowy dataset domyslny
- `01_surowe_z_bing_cleaned\{kategoria}` - wynik czyszczenia i deduplikacji
- `02_przefiltrowane_ai\{kategoria}` - podzbior demo po selekcji
- `03_gotowe_do_treningu\{split}\{kategoria}` - finalne splity `train`, `validation`, `test`
- `04_wynik_eksportu` - model i manifesty eksportu

## Kluczowe moduly, klasy i funkcje

### `rabbit_demo\pipeline.py`

- `TrainingMetrics`, `DemoSummary`, `DatasetAuditSummary`, `DatasetCleaningSummary` - glowny kontrakt danych
- publiczne wrappery `prepare_demo_data()`, `train_model()`, `audit_source_data()`, `clean_source_data()`, `predict_image()`
- `export_artifacts()` i `run_demo()` - orkiestracja przeplywu

### `rabbit_demo\contracts.py`

- `DemoConfig` - zrodlo prawdy dla katalogow, splitow, progow, wersji modelu i datasetu oraz hiperparametrow
- `CATEGORIES`, `SPLITS` - stale domenowe
- dataclasses summary i metryk - wspolny kontrakt miedzy modulami

### `rabbit_demo\data_prep.py`

- `FolderImageDataset` - adapter datasetu dla PyTorch
- `compute_split_sizes()` - wyliczanie splitow
- `prepare_demo_data()` - przygotowanie katalogow i splitow
- `audit_source_data()` - audyt surowego datasetu
- `clean_source_data()` - czyszczenie, deduplikacja i raport czyszczenia

### `rabbit_demo\artifacts.py`

- `ModelManifest` - typowany kontrakt manifestu artefaktu
- `build_manifest_payload()` - budowa ujednoliconego payloadu manifestu
- `load_manifest()` - walidacja i ladowanie manifestu
- `load_exported_model()` - bezpieczne ladowanie TorchScript/ONNX
- `predict_image()` - inferencja oparta o zweryfikowany manifest

### `rabbit_demo\training.py`

- `build_model()` - architektura CNN
- `train_model()` - trening i ewaluacja
- `evaluate_loss_and_accuracy()` / `evaluate_test_set()` - metryki
- `determine_production_readiness()` - quality gates modelu

## Granice odpowiedzialnosci

- `rabbit_demo\pipeline.py` powinien pozostac cienka warstwa publicznej orkiestracji
- `rabbit_demo\data_prep.py` powinien pozostac warstwa danych i transformacji obrazow
- `rabbit_demo\training.py` powinien pozostac warstwa modelu, treningu i ewaluacji
- `rabbit_demo\artifacts.py` powinien pozostac warstwa kontraktu artefaktow i inferencji
- skrypty w katalogu glownym powinny pozostac cienkie i nie powielac walidacji biznesowej
- notebooki w `notebooks\` nie powinny byc traktowane jako produkcyjny punkt wejscia
