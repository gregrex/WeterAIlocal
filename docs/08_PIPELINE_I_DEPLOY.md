# Pipeline i deploy

## Aktualny sposob uruchomienia

```powershell
python audit_data.py --project-root .
python clean_data.py --project-root .
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript
python predict.py 03_gotowe_do_treningu\test\myksomatoza\000.jpg --output-dir 04_wynik_eksportu
python -m pytest -q
```

## Minimalny pipeline CI

1. Instalacja zaleznosci
2. `python -m pytest -q`
3. `pytest tests\test_cli.py -q` jako smoke run CLI na malym sztucznym datasecie
4. publikacja artefaktow tylko po przejsciu testow

## Deploy

Aktualnie brak wydzielonego procesu wdrozeniowego. Repo wymaga najpierw:
- przypietych zaleznosci,
- pipeline'u CI,
- polityki wersji artefaktow,
- rozdzielenia eksperymentow od release'u.

## Status

- minimalny workflow CI jest dodany w `.github\workflows\ci.yml`
- workflow uruchamia pelny `pytest` oraz dedykowany smoke test CLI
