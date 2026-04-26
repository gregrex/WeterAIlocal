# Strategia testow

## Narzedzie

- `python -m pytest -q`

## Poziomy testow

### Jednostkowe

- `compute_split_sizes`
- walidacja `DemoConfig`
- walidacja manifestu i sciezek artefaktow
- walidacja progow inferencji

### Integracyjne

- `prepare_demo_data()`
- `clean_source_data()`
- `run_demo()`
- `predict_image()`
- weryfikacja metadanych benchmarku srodowiska, przepustowosci treningu, historii per-epoka, opcjonalnych metryk GPU i wersjonowania artefaktow w `metrics.json` i `demo_summary.json`
- weryfikacja integralnosci `artifact_size_bytes` i checksum w `model_manifest.json`

### Smoke / end-to-end

Zaimplementowane:
- pelny przebieg CLI na syntetycznych danych
- uruchomienie `predict.py` na wyeksportowanym modelu
- weryfikacja przyjaznych komunikatow `stderr` oraz braku tracebacka w typowym bledzie CLI
- weryfikacja realnego kodu wyjscia `--fail-on-quality-gate`
- weryfikacja generowania `demo_report.html` jako wizualnego raportu wynikow

## Zasady

- testy nie powinny zalezec od realnych danych repozytorium
- nalezy tworzyc dane syntetyczne w `tmp_path`
- testy maja obejmowac scenariusze pozytywne i negatywne
- dane syntetyczne sa akceptowalne, ale test musi wykonywac realne sciezki produkcyjne, a nie stuby udajace pipeline
- nie nalezy maskowac nieoczekiwanych bledow programistycznych tylko po to, aby test przechodzil
