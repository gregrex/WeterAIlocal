# WeterAIlocal

Lokalny projekt Python/PyTorch do audytu, czyszczenia, przygotowania danych, trenowania i uruchamiania klasyfikatora obrazow chorob krolikow.

Repo nie jest aplikacja webowa ani systemem z kontami uzytkownikow. Produktem jest lokalny pipeline ML/CLI z artefaktami JSON i statycznymi stronami HTML generowanymi po demie:

- `doctor.py` - operatorski preflight/healthcheck,
- `demo_report.html` - dashboard release'u,
- `landing_page.html` - landing/demo page do pokazow i odbioru produktu.

## Wymagania

- Python 3.11+
- `pip install -r requirements.txt`
- opcjonalnie `onnx` i `onnxruntime`, jesli chcesz eksport i inferencje ONNX

Model produkcyjny korzysta z `torchvision` i transfer learningu na `resnet18`; pakiet jest juz ujety w `requirements.txt`.

## Szybki start

```powershell
python doctor.py --project-root .
python audit_data.py --project-root .
python clean_data.py --project-root .
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript --archive-release
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript --package-release
python history.py --output-dir 04_wynik_eksportu --compare-latest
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

## Preflight i healthcheck

```powershell
python doctor.py --project-root .
python doctor.py --project-root . --skip-output-artifacts
python doctor.py --project-root . --skip-source-dataset --skip-output-artifacts --strict
```

`doctor.py` sprawdza:

1. wersje runtime'u Pythona,
2. obecne zaleznosci runtime (`Pillow`, `torch`, `torchvision`),
3. opcjonalna gotowosc ONNX,
4. stan datasetu zrodlowego,
5. poprawne i bezpieczne artefakty eksportu.

Domyslny prog `--clean-samples-per-class` w `doctor.py` jest teraz zgodny z produkcyjnym baseline `DemoConfig`, wiec preflight ocenia dataset wedlug tych samych wymagan, z ktorymi uruchamia sie `demo.py`.
Jesli manifest jest technicznie poprawny, ale model nie przechodzi quality gates, `doctor.py` zwroci ostrzezenie zamiast zielonego statusu release'u.

## Struktura przeplywu

1. `audit_data.py` - audytuje surowy dataset i wykrywa niepoprawne pliki oraz duplikaty.
2. `clean_data.py` - tworzy oczyszczony, zdeduplikowany dataset.
3. `demo.py` - przygotowuje splity, trenuje model, liczy metryki i eksportuje artefakty.
4. `predict.py` - laduje wyeksportowany model i wykonuje inferencje dla pojedynczego obrazu.

## Procesy biznesowe produktu

Procesy wymagane:

1. audyt i kuracja danych zrodlowych,
2. przygotowanie danych treningowych,
3. trening i ewaluacja modelu,
4. quality gates release'u,
5. eksport artefaktow i kontrola integralnosci.

Procesy opcjonalne:

1. generowanie HTML dashboardu i landing page,
2. probki predykcji do bundle'u demo,
3. archiwizacja release bundle'u,
4. paczkowanie release bundle'u do ZIP.

`demo_summary.json`, `demo_report.html` i CLI `demo.py` raportuja teraz te procesy jawnie wraz ze statusem `completed`, `blocked` albo `not_enabled`.
Kazde uruchomienie `demo.py` zapisuje tez rekord do lokalnej bazy SQLite `04_wynik_eksportu\\release_registry.sqlite`.
`history.py` pozwala liste ostatnich runow i porownanie dwoch najnowszych release'ow albo wskazanych `run_id`.

## Struktura pakietu

- `rabbit_demo\pipeline.py` - publiczna warstwa orkiestracji i kompatybilne wrappery API
- `rabbit_demo\data_prep.py` - przygotowanie danych, audyt, czyszczenie i transformacje obrazow
- `rabbit_demo\training.py` - model, trening, ewaluacja i quality gates
- `rabbit_demo\artifacts.py` - schema manifestu, walidacja artefaktow i inferencja
- `rabbit_demo\health.py` - operatorskie checki gotowosci runtime, datasetu i eksportu
- `rabbit_demo\contracts.py` - wspolne kontrakty danych, konfiguracja i stale domenowe

## Warstwa prezentacyjna

Po `demo.py` w `04_wynik_eksportu` powstaja:

- `demo_report.html` - dashboard release'u z metrykami, blockerami, confusion matrix i probkami predykcji,
- `landing_page.html` - landing/demo page z opisem produktu, workflow, FAQ i CTA,
- `demo_summary.json` - kanoniczne podsumowanie uruchomienia,
- `release_registry.sqlite` - trwały rejestr runow, release'ow i statusow procesow biznesowych,
- `metrics.json` - metryki treningu i benchmark,
- `model_manifest.json` - bezpieczny kontrakt artefaktu modelu.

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
- produkcyjny trening korzysta z transfer learningu `resnet18`; przy pierwszym uruchomieniu wagi backbone'u moga zostac pobrane do cache PyTorch
- domyslny baseline release'u to `159` unikalnych obrazow na klase, `320` obrazow treningowych po augmentacji, split `0.1/0.1`, wejscie `224x224` i `12` epok
- opcja `--archive-release` kopiuje komplet wygenerowanego bundle'u do `04_wynik_eksportu/releases/<release_id>`
- opcja `--package-release` tworzy tez paczke `04_wynik_eksportu/releases/<release_id>.zip`
- `metrics.json` i `demo_summary.json` zawieraja lekki benchmark uruchomienia: czas treningu, przepustowosc probek, liczebnosc splitow, liczbe parametrow modelu, wersje PyTorch/Pythona oraz metadane platformy i CPU; przy CUDA dochodza peak memory GPU globalnie i per-epoka.
- serializowane sciezki w summary i manifestach sa zapisywane jako relatywne POSIX-style, aby artefakty byly przenosne miedzy Windows i Linux.

## Konfiguracja srodowiska

- skopiuj `.env.example` do `.env`, jesli chcesz lokalnie ustawic `WETERAI_MANIFEST_SIGNING_KEY`
- `DemoConfig` odrzuca katalogi absolutne, traversal (`..`) oraz nakladajace sie katalogi robocze
- te same ograniczenia katalogow obowiazuja teraz rowniez dla `audit_data.py`, `clean_data.py` i `doctor.py`
- pliki generowane (`02_*`, `03_*`, `04_*`) sa ignorowane przez `.gitignore`

## Docker / Compose

```powershell
docker build -t weterailocal .
docker build --build-arg WETERAI_PRECACHE_RESNET18=1 -t weterailocal .
docker run --rm weterailocal
docker compose run --rm weterai python doctor.py --project-root . --skip-output-artifacts
```

Kontener uruchamia domyslnie `doctor.py`, a healthcheck obrazu korzysta z trybu `--strict`.
Jesli ustawisz `--build-arg WETERAI_PRECACHE_RESNET18=1`, obraz pobierze i zachowa w cache wagi `resnet18` juz podczas builda.

## CI

Repo zawiera workflow GitHub Actions w `.github\workflows\ci.yml`, ktory:

1. instaluje zaleznosci,
2. uruchamia `doctor.py` w trybie preflight,
3. uruchamia pelne testy `pytest`,
4. uruchamia dedykowany smoke test CLI,
5. generuje maly release bundle demo na syntetycznym datasecie,
6. publikuje ZIP bundle'u i kluczowe artefakty HTML/JSON jako artefakt workflow.
