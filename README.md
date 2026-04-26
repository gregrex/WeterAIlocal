# WeterAIlocal

Lokalny projekt Python/PyTorch do audytu, czyszczenia, przygotowania danych, trenowania i uruchamiania klasyfikatora obrazow chorob krolikow.

## Wymagania

- Python 3.11+
- `pip install -r requirements.txt`
- opcjonalnie `onnx` i `onnxruntime`, jesli chcesz eksport i inferencje ONNX

## Szybki start

```powershell
python audit_data.py --project-root .
python clean_data.py --project-root .
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript
python predict.py 03_gotowe_do_treningu\test\myksomatoza\000.jpg --output-dir 04_wynik_eksportu
```

## Testy

```powershell
pytest -q
python -m pytest -q
pytest tests\test_pipeline.py -q
pytest tests\test_cli.py -q
```

Skrypty CLI zachowuja stabilny wynik maszynowy na `stdout` (`STATUS` + JSON), a czytelne komunikaty operatorskie i wskazowki trafiaja na `stderr`.

## Struktura przeplywu

1. `audit_data.py` - audytuje surowy dataset i wykrywa niepoprawne pliki oraz duplikaty.
2. `clean_data.py` - tworzy oczyszczony, zdeduplikowany dataset.
3. `demo.py` - przygotowuje splity, trenuje model, liczy metryki i eksportuje artefakty.
4. `predict.py` - laduje wyeksportowany model i wykonuje inferencje dla pojedynczego obrazu.

## Struktura pakietu

- `rabbit_demo\pipeline.py` - publiczna warstwa orkiestracji i kompatybilne wrappery API
- `rabbit_demo\data_prep.py` - przygotowanie danych, audyt, czyszczenie i transformacje obrazow
- `rabbit_demo\training.py` - model, trening, ewaluacja i quality gates
- `rabbit_demo\artifacts.py` - schema manifestu, walidacja artefaktow i inferencja
- `rabbit_demo\contracts.py` - wspolne kontrakty danych, konfiguracja i stale domenowe

## Eksperymenty

- notebooki eksperymentalne sa przechowywane w `notebooks\`

## Uwagi operacyjne

- Domyslny surowy dataset to `01_surowe_z_bing`.
- Jesli chcesz trenowac na oczyszczonych danych, ustaw `--source-dir 01_surowe_z_bing_cleaned`.
- Artefakty eksportu sa zapisywane do `04_wynik_eksportu`.
- `demo.py` zapisuje tez statyczny raport `demo_report.html`, ktory mozna otworzyc lokalnie w przegladarce jako czytelny widok wynikow.
- Manifest modelu jest walidowany przed inferencja; artefakt musi pozostac w katalogu wyjscia.
- `model_manifest.json` zawiera `manifest_version`, `artifact_sha256`, `artifact_size_bytes`, `model_version`, `dataset_version` oraz `release_id`; ladowanie modelu odrzuca artefakty z niezgodna suma kontrolna lub rozmiarem.
- Jesli ustawisz zmienna srodowiskowa `WETERAI_MANIFEST_SIGNING_KEY`, eksport doda do manifestu podpis `hmac-sha256`, a ladowanie bedzie go weryfikowac.
- `metrics.json` i `demo_summary.json` zawieraja lekki benchmark uruchomienia: czas treningu, przepustowosc probek, liczebnosc splitow, liczbe parametrow modelu, wersje PyTorch/Pythona oraz metadane platformy i CPU; przy CUDA dochodza peak memory GPU globalnie i per-epoka.

## CI

Repo zawiera workflow GitHub Actions w `.github\workflows\ci.yml`, ktory:

1. instaluje zaleznosci,
2. uruchamia pelne testy `pytest`,
3. uruchamia dedykowany smoke test CLI.
