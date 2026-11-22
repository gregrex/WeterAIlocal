# Pipeline i deploy

## Aktualny sposob uruchomienia

```powershell
python doctor.py --project-root .
python audit_data.py --project-root .
python clean_data.py --project-root .
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript
python predict.py 03_gotowe_do_treningu\test\myksomatoza\000.jpg --output-dir 04_wynik_eksportu
python -m pytest -q
```

## Minimalny pipeline CI

1. Instalacja zaleznosci
2. `python doctor.py --project-root . --skip-source-dataset --skip-output-artifacts --strict`
3. `python -m pytest -q`
4. `pytest tests\test_cli.py -q` jako smoke run CLI na malym sztucznym datasecie
5. wygenerowanie malego bundle'u demo na syntetycznym datasecie
6. publikacja ZIP bundle'u oraz kluczowych artefaktow HTML/JSON jako artefaktu workflow

## Deploy

Repo ma teraz minimalny, praktyczny proces wdrozeniowy dla produktu CLI:

1. skopiuj `.env.example` do `.env`, jesli potrzebujesz podpisywania manifestow
2. uruchom `python doctor.py --project-root .`
3. wykonaj `python clean_data.py --project-root .`
4. wykonaj `python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript`
5. zweryfikuj `04_wynik_eksportu\demo_report.html` oraz `04_wynik_eksportu\landing_page.html`
6. wykonaj inferencje kontrolna przez `predict.py`
7. opcjonalnie uzyj `--archive-release`, aby zapisac kopie bundle'u do `04_wynik_eksportu\releases\<release_id>`
8. opcjonalnie uzyj `--package-release`, aby wygenerowac paczke `04_wynik_eksportu\releases\<release_id>.zip`

Domyslna konfiguracja `demo.py` odpowiada zwalidowanemu baseline'owi produkcyjnemu:

- `159` unikalnych obrazow na klase,
- `320` obrazow treningowych po augmentacji na klase,
- split `0.1 / 0.1`,
- wejscie `224x224`,
- `12` epok,
- transfer learning `resnet18`.

### Docker

```powershell
docker build -t weterailocal .
docker build --build-arg WETERAI_PRECACHE_RESNET18=1 -t weterailocal .
docker run --rm weterailocal
docker compose run --rm weterai python doctor.py --project-root . --skip-output-artifacts
```

### Healthcheck

- lokalnie: `python doctor.py --project-root .`
- w kontenerze: healthcheck obrazu uruchamia `doctor.py --strict` z pominiestym datasetem i artefaktami
- opcjonalnie obraz moze pre-cache'owac wagi `resnet18` przez `WETERAI_PRECACHE_RESNET18=1` na etapie builda

## Status

- minimalny workflow CI jest dodany w `.github\workflows\ci.yml`
- workflow uruchamia `doctor.py`, pelny `pytest` oraz dedykowany smoke test CLI
- repo zawiera `Dockerfile`, `docker-compose.yml`, `.dockerignore` i `.env.example`
- finalna walidacja wykazala: `32 passed`, `doctor.py --strict = ok`, `docker build = ok`
