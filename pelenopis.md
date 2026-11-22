<!-- PORTFOLIO-AUDIT-START -->
# WeterAIlocal — pełny opis

Przegląd: 2026-11-15. Klasyfikacja: **pipeline ML / klasyfikator obrazów**.

## Przeznaczenie i odbiorcy

Lokalny Python/PyTorch: audyt i czyszczenie obrazów chorób królików, trening i CLI; statyczne HTML to raporty, nie wieloużytkownikowy serwis.

Odbiorcy: Hodowcy królików, technicy weterynarii

## Stan i ocena

**40% — szacunek ukończenia zakresu docelowego, z niepewnością około ±15 punktów procentowych (dla koncepcji i archiwów ±25).**

Nie deklarować diagnozy klinicznej na podstawie samego accuracy i wygenerowanego demo_report.html.

Manifesty i przykładowe źródła wskazano poniżej; wersje narzędzi należy przypiąć według aktywnego projektu.

Ocena obejmuje drogę od obecnego materiału do wersji użytecznej dla odbiorcy końcowego. Obecność kodu, APK, modeli, deklaracji README lub dawnych raportów testowych nie oznacza odbioru produkcyjnego. W tym audycie nie uruchamiano aplikacji, instalatorów, treningów ani wdrożeń. Przegląd dotyczy struktury i wybranych materiałów, nie każdej linii kodu.

## Materiały stanowiące podstawę przeglądu

- [README.md](<README.md>)
- [docker_dev/README.md](<docker_dev/README.md>)
- [notebooks/README.md](<notebooks/README.md>)
- [docker-compose.yml](<docker-compose.yml>)
- [Dockerfile](<Dockerfile>)
- [requirements.txt](<requirements.txt>)
- [docker_dev/Dockerfile](<docker_dev/Dockerfile>)
- [audit_data.py](<audit_data.py>)
- [clean_data.py](<clean_data.py>)
- [demo.py](<demo.py>)
- [doctor.py](<doctor.py>)
- [history.py](<history.py>)

## Weryfikacja i granice dowodów

Znalezione przykładowe pliki związane z testami (nie potwierdza to ich wyniku):

- [tests/conftest.py](<tests/conftest.py>)
- [tests/test_cli.py](<tests/test_cli.py>)
- [tests/test_cli_ui.py](<tests/test_cli_ui.py>)

Plan dojścia do wydania: [plandokonczenia.md](plandokonczenia.md). Zasoby do potwierdzenia: [braki.md](braki.md).
<!-- PORTFOLIO-AUDIT-END -->
