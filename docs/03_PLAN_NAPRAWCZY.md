# Plan naprawczy

## Etap 1 - krytyczne bezpieczenstwo

- walidacja manifestu modelu
- ochrona przed traversal w `artifact_path`
- spojny kontrakt eksport/inferencja dla TorchScript i ONNX

## Etap 2 - walidacje

- walidacja danych wejsciowych CLI i artefaktow
- walidacja struktury datasetu przed treningiem
- walidacja srodowiska zaleznosci opcjonalnych

## Etap 3 - testy jednostkowe i integracyjne

- manifest i inferencja
- edge-case'y splitow i datasetu
- testy bledow konfiguracyjnych

## Etap 4 - scenariusze end-to-end

- uruchomienie `audit_data.py`
- uruchomienie `clean_data.py`
- uruchomienie `demo.py` na syntetycznych danych
- uruchomienie `predict.py` na wyeksportowanym modelu

## Etap 5 - refaktoryzacja architektury

- wydzielenie warstwy manifestu i walidacji
- wydzielenie pomocniczych walidatorow konfiguracji i srodowiska
- wydzielenie kontraktow danych do modulu wspolnego
- ograniczenie odpowiedzialnosci `pipeline.py`, ktory byl monolitem logicznym

## Etap 6 - UX

Projekt nie ma interfejsu web/mobile. Etap UX dotyczy:
- ergonomii CLI,
- spojnosc komunikatow bledow,
- czytelnosci artefaktow JSON,
- instrukcji uruchomienia i szybkiego onboardingu.

## Etap 7 - dane i konfiguracja

- jawny plik zaleznosci
- polityka wersji artefaktow
- separacja danych eksperymentalnych i wynikowych

## Etap 8 - CI/CD i deploy

- pipeline `restore -> test -> smoke`
- opcjonalnie Docker dla reprodukowalnosci srodowiska
- release checklist i wersjonowanie artefaktow
