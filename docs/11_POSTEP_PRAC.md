# Postep prac

## Iteracja 1

### Zrobione

- przeanalizowano cala dostepna logike Python i testy
- zidentyfikowano krytyczny problem spojnosc eksport/inferencja
- dodano walidacje manifestu i ochrony przed traversal
- dodano testy negatywne dla manifestu i inferencji
- przygotowano pakiet dokumentacji audytowej

### Wynik

- status testow: `10 passed`
- status krytycznych ryzyk: najwazniejsze ryzyko w warstwie inferencji zostalo usuniete

### Nastepne kroki

1. Dodac jawny plik zaleznosci.
2. Dodac smoke testy CLI.
3. Rozbic `pipeline.py` na mniejsze moduly.

## Iteracja 2

### Zrobione

- dodano `requirements.txt`
- dodano `README.md` z bootstrapem i komendami
- naprawiono uruchamianie testow przez zwykle `pytest`
- dodano smoke test CLI obejmujacy `audit_data.py`, `clean_data.py`, `demo.py` i `predict.py`
- zaktualizowano instrukcje Copilot i dokumentacje operacyjna

### Wynik

- status testow: `11 passed` oraz `1 passed` dla bezposredniego uruchomienia smoke testu CLI

### Nastepne kroki

1. Dodac CI uruchamiajace testy i smoke flow.
2. Rozbic `pipeline.py` na mniejsze moduly.
3. Dodac wersjonowanie oraz checksumy artefaktow modelu.

## Iteracja 3

### Zrobione

- dodano `manifest_version` i `artifact_sha256` do manifestu modelu
- dodano walidacje checksumy artefaktu podczas ladowania
- dodano testy dla nieobslugiwanej wersji manifestu i uszkodzonego artefaktu
- dodano minimalny workflow CI w GitHub Actions
- zaktualizowano README, instrukcje Copilot i dokumentacje bezpieczenstwa/deploy

### Wynik

- artefakty modelu sa teraz wersjonowane i weryfikowane integralnosciowo przed inferencja

### Nastepne kroki

1. Rozbic `pipeline.py` na mniejsze moduly.
2. Odseparowac notebooki i eksperymentalne zasoby od glownej sciezki produkcyjnej.
3. Dodac bardziej formalne wersjonowanie release'owych modeli i datasetu.

## Iteracja 4

### Zrobione

- wydzielono warstwe artefaktow i inferencji do `rabbit_demo\artifacts.py`
- pozostawiono zgodne wstecznie wrappery w `rabbit_demo\pipeline.py`
- zaktualizowano README, instrukcje Copilot i dokument architektury

### Wynik

- `pipeline.py` ma mniejszy zakres odpowiedzialnosci
- kontrakt artefaktow i inferencja maja teraz dedykowany modul

### Nastepne kroki

1. Rozbic pozostala czesc `pipeline.py` na data prep i training.
2. Uporzadkowac notebooki eksperymentalne.
3. Dodac formalne wersjonowanie modeli i datasetu.

## Iteracja 5

### Zrobione

- wydzielono `rabbit_demo\data_prep.py` z logika datasetu, audytu, czyszczenia i transformacji
- wydzielono `rabbit_demo\training.py` z logika modelu, treningu i quality gates
- pozostawiono `rabbit_demo\pipeline.py` jako stabilna warstwe publicznego API
- zaktualizowano README, instrukcje Copilot i dokument architektury

### Wynik

- glowny monolit zostal rozbity na trzy dedykowane moduly wewnetrzne
- zewnetrzne wywolania CLI i testy pozostaly zgodne

### Nastepne kroki

1. Wydzielic kontrakty danych do wspolnego modulu.
2. Uporzadkowac notebooki eksperymentalne.
3. Dodac formalne wersjonowanie modeli i datasetu.

## Iteracja 6

### Zrobione

- wydzielono `rabbit_demo\contracts.py` z `DemoConfig`, stale domenowe i summary dataclasses
- dodano formalne pola `model_version` i `dataset_version` do konfiguracji, manifestu i podsumowan
- dodano wczesna walidacje datasetu przed przygotowaniem splitow
- przeniesiono notebooki eksperymentalne do `notebooks\`
- zaktualizowano README, instrukcje Copilot i dokumentacje walidacji/audytu/release readiness

### Wynik

- plan refaktoryzacji i hardeningu zdefiniowany w dokumentacji zostal zrealizowany do konca w granicach aktualnego repozytorium
- pozostaly jedynie ryzyka resztkowe i potencjalne usprawnienia, nie otwarte krytyczne braki
- finalna weryfikacja: `15 passed` oraz `1 passed` dla dedykowanego smoke testu CLI

### Nastepne kroki

1. Dodac prosty benchmark zasobow i czasu treningu.
2. Rozwazyc podpisy release'owych artefaktow ponad checksumy.
3. Rozwazyc dalsze uporzadkowanie eksperymentow w `notebooks\`.

## Iteracja 7

### Zrobione

- dodano lekki benchmark treningu do `metrics.json` i `demo_summary.json`
- rozszerzono benchmark o wersje PyTorch oraz informacje o dostepnosci CUDA/urzadzeniu
- rozszerzono testy o weryfikacje benchmarku i wersjonowania metryk
- dodano `notebooks\README.md` z zasadami dla eksperymentow
- zaktualizowano README i backlog resztkowy

### Wynik

- repo ma teraz podstawowe metryki wydajnosciowe bez dodatkowych zaleznosci systemowych
- katalog `notebooks\` ma jawny status eksperymentalny

### Nastepne kroki

1. Rozwazyc rozszerzenie benchmarku o dodatkowe metryki CPU/GPU.
2. Rozwazyc podpisy release'owych artefaktow ponad checksumy.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 8

### Zrobione

- dodano formalny `release_id` wyprowadzany z wersji modelu i datasetu
- przewiazano `release_id` przez konfiguracje, manifest, summary, metryki i CLI
- rozszerzono testy i dokumentacje release versioningu

### Wynik

- artefakty eksportu maja teraz jawny identyfikator release'u niezalezny od samych nazw plikow

### Nastepne kroki

1. Rozwazyc rozszerzenie benchmarku o dodatkowe metryki CPU/GPU.
2. Rozwazyc podpisy release'owych artefaktow ponad checksumy.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 9

### Zrobione

- rozszerzono benchmark o przepustowosc treningu, wersje Pythona, platforme i liczbe CPU
- dodano `artifact_size_bytes` do manifestu i walidacji integralnosci artefaktu
- rozszerzono testy regresyjne o metadane benchmarku i mismatch rozmiaru artefaktu

### Wynik

- release artefaktu jest lepiej porownywalny miedzy hostami, a manifest wykrywa juz nie tylko zly checksum, ale tez niespojne rozmiary plikow

### Nastepne kroki

1. Rozwazyc dodatkowe metryki GPU lub per-epoka, jesli benchmark ma porownywac wiele hostow.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 11

### Zrobione

- dodano do historii treningu metryki `epoch_duration_seconds` i `epoch_train_samples_per_second`
- rozszerzono testy regresyjne o walidacje historii benchmarku per-epoka
- zaktualizowano README i strategia testow pod nowy zakres benchmarku

### Wynik

- benchmark pozwala teraz analizowac nie tylko czas calkowity treningu, ale tez stabilnosc i throughput kolejnych epok

### Nastepne kroki

1. Rozwazyc monitoring zasobow GPU, jesli benchmark ma sluzyc do porownan wydajnosciowych na wielu hostach.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 12

### Zrobione

- dodano globalne i per-epoka metryki peak memory GPU oparte o `torch.cuda`
- zachowano kompatybilnosc dla hostow CPU-only przez raportowanie zerowych wartosci bez dodatkowych zaleznosci
- rozszerzono testy oraz dokumentacje benchmarku

### Wynik

- benchmark odroznia teraz nie tylko czas treningu, ale tez koszt pamieci GPU dla poszczegolnych release'ow i epok

### Nastepne kroki

1. Rozwazyc bardziej szczegolowy monitoring GPU, jesli benchmark ma sluzyc do porownan wydajnosciowych na wielu hostach.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 13

### Zrobione

- dodano wspolna warstwe UX dla CLI z czytelnymi komunikatami postepu i podsumowania na `stderr`
- zachowano stabilny kontrakt `stdout` dla automatyzacji: naglowek statusu + JSON
- dodano przyjazna obsluge bledow CLI bez surowego tracebacka dla typowych scenariuszy uzytkownika

### Wynik

- repo nadal nie ma UI web/mobile, ale jego realny interfejs uzytkownika - CLI - jest teraz bardziej czytelny, przewidywalny i operacyjnie wygodniejszy

### Nastepne kroki

1. Rozwazyc bardziej szczegolowy monitoring GPU, jesli benchmark ma sluzyc do porownan wydajnosciowych na wielu hostach.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 14

### Zrobione

- przeaudytowano realizm testow i potwierdzono, ze uruchamiaja realne sciezki pipeline na danych syntetycznych, a nie fake stuby
- usunieto zbyt szerokie `except Exception` z warstwy CLI na rzecz obslugi tylko oczekiwanych bledow uzytkownika/srodowiska
- dodano testy pilnujace, ze nieoczekiwane bledy programistyczne nie sa maskowane oraz ze `--fail-on-quality-gate` zwraca realny kod 2

### Wynik

- testy pozostaly realne, a dodatkowo przestaly byc poblasliwe wobec ukrywania prawdziwych bugow w CLI

### Nastepne kroki

1. Rozwazyc bardziej szczegolowy monitoring GPU, jesli benchmark ma sluzyc do porownan wydajnosciowych na wielu hostach.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 15

### Zrobione

- dodano statyczny raport `demo_report.html` generowany po `demo.py`
- raport pokazuje release, accuracy, throughput, blockers, splity i probki predykcji w czytelnym ukladzie HTML
- rozszerzono testy o weryfikacje obecnosci raportu i jego podstawowej zawartosci

### Wynik

- repo ma teraz realna warstwe wizualna dla najwazniejszego przeplywu uzytkownika, mimo braku aplikacji web/mobile

### Nastepne kroki

1. Rozwazyc bardziej szczegolowy monitoring GPU, jesli benchmark ma sluzyc do porownan wydajnosciowych na wielu hostach.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.

## Iteracja 10

### Zrobione

- dodano opcjonalne podpisywanie `model_manifest.json` algorytmem `hmac-sha256`
- podpis jest sterowany przez zmienna srodowiskowa `WETERAI_MANIFEST_SIGNING_KEY`, bez trzymania sekretow w repo
- rozszerzono testy o scenariusze: podpis poprawny, brak klucza weryfikacji i bledny podpis

### Wynik

- release'owe artefakty maja teraz dodatkowa warstwe integralnosci ponad checksumy, przy zachowaniu zgodnosci wstecznej dla niesygnowanych manifestow

### Nastepne kroki

1. Rozwazyc dodatkowe metryki GPU lub per-epoka, jesli benchmark ma porownywac wiele hostow.
2. Rozwazyc asymetryczne podpisy release'owych artefaktow ponad obecny podpis HMAC.
3. Rozwazyc polityke publikacji release'ow oparta o `release_id`.
