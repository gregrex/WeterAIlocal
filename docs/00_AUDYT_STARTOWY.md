# Audyt startowy

## Stan repozytorium

Projekt jest lokalnym pipeline'em ML w Pythonie do klasyfikacji chorob krolikow na podstawie obrazow. Repozytorium nie zawiera warstwy web, mobile, API HTTP, bazy danych, Dockera ani pipeline'u CI/CD. Rdzen logiki znajduje sie w `rabbit_demo\pipeline.py`, a skrypty `audit_data.py`, `clean_data.py`, `demo.py` i `predict.py` sa cienkimi wrapperami CLI.

## Moduly

- `rabbit_demo\contracts.py` - kontrakty danych, konfiguracja i stale domenowe
- `rabbit_demo\pipeline.py` - publiczna orkiestracja i stabilne wrappery API
- `rabbit_demo\data_prep.py` - przygotowanie danych, audyt i czyszczenie datasetu
- `rabbit_demo\training.py` - trening, ewaluacja i quality gates
- `rabbit_demo\artifacts.py` - eksport, walidacja manifestu i inferencja
- `rabbit_demo\__init__.py` - eksport publicznych funkcji bibliotecznych
- `tests\test_pipeline.py` - testy jednostkowe i integracyjne pipeline'u
- `01_*`, `02_*`, `03_*`, `04_*` - dane wejsciowe i artefakty generowane przez pipeline
- `notebooks\*.ipynb` - eksperymenty, odseparowane od produkcyjnego przeplywu

## Najwazniejsze ustalenia

### Krytyczne

1. **Niespojny kontrakt eksport/inferencja** - eksport mogl przejsc w ONNX, podczas gdy inferencja obslugiwala tylko TorchScript. **Naprawiono.**
2. **Brak walidacji `model_manifest.json` i sciezki artefaktu** - mozliwa byla podmiana manifestu i zaladowanie nieoczekiwanego pliku spoza katalogu wyjscia. **Naprawiono.**

### Wysokie

1. **Brak CI/CD i automatycznego smoke testu poza lokalnym srodowiskiem**.
2. **Brak twardego rozdzielenia artefaktow eksperymentalnych od kodu produkcyjnego** - notebooki i dane znajduja sie w tym samym repozytorium.
3. **Brak wersjonowania artefaktow modelu i datasetu**.

### Srednie

1. **Brak walidacji istnienia i kompletosci zbioru zrodlowego przed pelnym treningiem**.
2. **Brak jawnych benchmarkow jakosci modelu i procedury akceptacji release'u**.
3. **Brak osobnego pliku konfiguracyjnego zaleznosci (`requirements.txt` / `pyproject.toml`)**.

### Niskie

1. **Brak README**.
2. **Brak standardu dla wersjonowania artefaktow modelu i datasetu**.

## Brakujace walidacje

- walidacja kompletnego manifestu eksportu modelu - **uzupelniono**
- walidacja `artifact_path` i zgodnosci rozszerzenia z `export_format` - **uzupelniono**
- walidacja progu `confidence_threshold` w inferencji - **uzupelniono**
- walidacja gotowosci srodowiska ONNX do exportu i inferencji - **uzupelniono**
- walidacja istnienia i struktury danych zrodlowych przed uruchomieniem pelnego pipeline'u - **otwarte**

## Brakujace testy

- testy walidacji manifestu - **dodano**
- testy ochrony przed path traversal w manifeście - **dodano**
- testy inferencji dla blednych progow - **dodano**
- testy zachowania ONNX przy braku runtime - **dodano**
- smoke testy CLI jako scenariusze end-to-end - **otwarte**

## Problemy UX/UI

Projekt nie ma UI graficznego. Obszarem UX jest CLI i artefakty JSON.

- plus: skrypty CLI sa proste i zwracaja czytelne JSON-y
- minus: brak README, brak przewodnika uruchomienia, brak jednoznacznego rozdzialu trybu eksperymentalnego i produkcyjnego

## Problemy wydajnosciowe

- obraz jest materializowany przez `list(image.getdata())`, co jest proste, ale nieoptymalne dla duzych zbiorow
- brak cache'owania hashy i statystyk datasetu
- brak kontroli czasu treningu i zuzycia GPU/CPU

## Problemy DevOps / konfiguracji

- brak CI/CD
- brak Dockera
- brak zewnetrznego health/smoke check poza lokalnymi testami
- brak polityki wersjonowania artefaktow i release'u
