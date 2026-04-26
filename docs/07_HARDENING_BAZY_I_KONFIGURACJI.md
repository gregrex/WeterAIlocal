# Hardening danych i konfiguracji

## Stan aktualny

Projekt nie posiada klasycznej bazy danych. Warstwa danych to system plikow i artefakty JSON/modelu.

## Zasady

1. Nie trzymac sekretow w repozytorium.
2. Dodac jawny plik zaleznosci z wersjami.
3. Traktowac `04_wynik_eksportu` jako katalog artefaktow release'owych, nie jako miejsce na pliki tymczasowe.
4. Walidowac manifest, checksumy i sciezki przed ladowaniem modelu.
5. Jesli release wymaga dodatkowej ochrony integralnosci, dostarczyc `WETERAI_MANIFEST_SIGNING_KEY` poza repo i wymuszac weryfikacje podpisu manifestu.
5. Rozwazyc podpisy release'owych artefaktow ponad obecna walidacje SHA-256.

## Dalsze kroki

- `requirements.txt` lub `pyproject.toml`
- polityka czyszczenia artefaktow tymczasowych
- wersjonowanie modelu i datasetu
