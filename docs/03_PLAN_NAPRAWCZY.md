# Plan naprawczy - status koncowy

## Zrealizowane etapy

### Etap 1 - krytyczne bezpieczenstwo

- walidacja manifestu modelu,
- ochrona przed traversal w `artifact_path`,
- spojny kontrakt eksport / inferencja dla TorchScript i ONNX.

### Etap 2 - walidacje i wejscia

- walidacja danych wejsciowych CLI i artefaktow,
- walidacja struktury datasetu przed treningiem,
- walidacja zaleznosci runtime,
- utwardzenie nazw katalogow i zakaz overlapow poza samym `DemoConfig`.

### Etap 3 - testy i scenariusze end-to-end

- testy manifestu, inferencji, splitow i edge-case'ow konfiguracji,
- smoke flow dla `audit_data.py`, `clean_data.py`, `demo.py`, `predict.py`,
- finalna pelna walidacja `pytest`, `doctor.py` i Docker build.

### Etap 4 - architektura i utrzymanie

- wydzielenie kontraktow, data prep, training, artifacts, runtime i reporting,
- pozostawienie `pipeline.py` jako stabilnej warstwy publicznej,
- zachowanie zgodnosci z architektura produktu CLI/ML.

### Etap 5 - UX i warstwa prezentacyjna

- czytelny UX CLI,
- przyjazne bledy operatorskie,
- dashboard HTML i landing page gotowe do demo / odbioru.

### Etap 6 - deploy readiness

- `doctor.py` jako preflight i healthcheck,
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`,
- minimalny CI z testami i smoke flow.

### Etap 7 - jakosc modelu

- transfer learning `resnet18`,
- lepszy preprocessing i augmentacja,
- TTA w ewaluacji i inferencji,
- produkcyjny baseline wpisany do domyslnej konfiguracji.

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

## Wynik koncowy

Plan naprawczy zostal zrealizowany. Repozytorium jest production-ready **w granicach aktualnego produktu**: lokalnego pipeline'u ML/CLI z artefaktami HTML i JSON, a nie systemu webowego z kontami.
