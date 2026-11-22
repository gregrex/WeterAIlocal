# Postep prac

## Milestone 1 - hardening artefaktow i inferencji

- walidacja manifestu, checksum i rozmiaru artefaktu,
- ochrona przed traversal w `artifact_path`,
- testy negatywne dla uszkodzonych artefaktow i nieprawidlowych manifestow.

## Milestone 2 - modularizacja produktu

- wydzielenie `contracts.py`, `data_prep.py`, `training.py`, `artifacts.py`, `runtime.py`, `reporting.py`,
- pozostawienie `pipeline.py` jako stabilnej warstwy publicznej,
- zachowanie zgodnosci CLI i testow.

## Milestone 3 - walidacje, benchmark i release metadata

- wczesna walidacja datasetu,
- `model_version`, `dataset_version`, `release_id`,
- benchmark czasu, throughput i metryk GPU / CPU w `metrics.json` oraz `demo_summary.json`.

## Milestone 4 - UX operatora

- wspolny UX dla CLI,
- czytelne komunikaty na `stderr`,
- stabilny kontrakt `stdout`: naglowek statusu + JSON,
- brak maskowania nieoczekiwanych bledow programistycznych.

## Milestone 5 - warstwa prezentacyjna

- generowanie `demo_report.html`,
- generowanie `landing_page.html`,
- testy pilnujace obecnosci i podstawowej zawartosci artefaktow HTML.

## Milestone 6 - deploy readiness

- `doctor.py` i `rabbit_demo\\health.py` jako preflight runtime, datasetu i artefaktow,
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`, `.gitignore`,
- CI uruchamiajace `doctor.py`, `pytest` i smoke test CLI.

## Milestone 7 - finalny hardening wejsc

- utwardzenie nazw katalogow i overlapow w wejsciach CLI,
- rozroznienie w `doctor.py` miedzy artefaktem poprawnym technicznie a releasem gotowym do promocji,
- uporzadkowanie dokumentacji operacyjnej i checklist release'owych.

## Milestone 8 - finalna jakosc modelu

- dodanie `torchvision` i transfer learningu `resnet18`,
- bezpieczny preprocessing obrazow z zachowaniem proporcji,
- mocniejsza augmentacja,
- TTA-backed evaluation i inferencja,
- znalezienie i wpisanie produkcyjnego baseline'u do domyslnej konfiguracji.

## Finalny baseline release'u

- `clean_samples_per_class = 159`
- `train_images_per_class = 320`
- `validation_split = 0.1`
- `test_split = 0.1`
- `image_size = 224`
- `batch_size = 16`
- `epochs = 12`
- `hidden_units = 128`
- `export_format = torchscript`

## Stan koncowy

- `python -m pytest -q` -> `32 passed`
- `python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript` -> `production_ready = true`
- `python doctor.py --project-root . --source-dir 01_surowe_z_bing_cleaned --strict` -> `ok`
- `docker build -t weterailocal-verification .` -> `ok`
- finalne metryki: `validation_accuracy = 0.7125`, `test_accuracy = 0.75`

## Dalsze opcjonalne kierunki

1. Rozwazyc asymetryczne podpisy artefaktow ponad obecny HMAC.
2. Rozwazyc zbuforowanie wag backbone'u w srodowisku release'owym, jesli host ma ograniczony dostep do sieci.
3. Rozwazyc bardziej szczegolowy benchmarking GPU, jesli repo ma sluzyc do porownan wielu hostow.
# 2026-10-18 — TASK-006: kontrola integralności ZIP

- Paczka release zawiera `bundle_integrity.json`: SHA-256 i rozmiar każdego pliku payloadu.
- Dodano `verify_release_package`, który waliduje manifest, listę wpisów i hash/rozmiar; manifest niepodpisany, więc nie jest dowodem autentyczności.
- Sprawdzenie: `py -3.11 -m pytest -q -p no:cacheprovider --basetemp %TEMP%\WeterAIlocal-TASK006-zip-20261018 tests/test_pipeline.py -k "package_release_bundle or verify_release_package"` — 4 PASS, 30 deselected.
- Pełna suite po zmianie: `py -3.11 -m pytest -q -p no:cacheprovider --basetemp %TEMP%\WeterAIlocal-TASK006-zip-full-20261018` — 43 PASS (95.05 s).
- Wyłącznie syntetyczne fixtures. TASK-006 pozostaje PARTIAL (podpis zewnętrzny, klucz i clean-room nadal otwarte).
