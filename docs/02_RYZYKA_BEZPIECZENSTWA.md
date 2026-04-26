# Ryzyka bezpieczenstwa

## Naprawione

### 1. Manifest bez walidacji

**Ryzyko:** mozliwosc podmiany `model_manifest.json`, nieprawidlowych typow danych i ladowania nieoczekiwanego artefaktu.

**Zmiana:** dodano `ModelManifest` oraz walidacje:
- wersji schematu manifestu,
- typow pol,
- zakresu `prediction_confidence_threshold`,
- checksumy SHA-256 artefaktu,
- zgodnosci rozszerzenia z formatem eksportu,
- zakazu sciezek absolutnych i traversal (`..`),
- wymuszenia, aby artefakt pozostawal w `04_wynik_eksportu`.

### 2. Niespojny eksport ONNX

**Ryzyko:** `export_format="auto"` mogl wybrac ONNX, ale inferencja nie wspierala ONNX, co prowadzilo do awarii po eksporcie.

**Zmiana:** auto-wybor ONNX zachodzi tylko wtedy, gdy dostepne sa jednoczesnie `onnx` i `onnxruntime`, a ladowanie modelu rozroznia TorchScript i ONNX.

## Otwarte

### Wysokie

1. Brak asymetrycznego podpisywania release'owych artefaktow modelu.
2. Brak separacji katalogow roboczych od danych produkcyjnych.
3. Brak polityki wersjonowania modelu, datasetu i manifestu.

### Srednie

1. Brak kontroli rozmiaru i liczby plikow w surowym datasecie przed dlugim procesem.
2. Brak bezpiecznej polityki dla notebookow eksperymentalnych.
3. Brak automatycznej walidacji srodowiska uruchomieniowego przed startem CLI.

## Zalecenia dalsze

1. Dodac plik zaleznosci i przypiete wersje pakietow.
2. Dodac pipeline CI: testy + smoke run `demo.py` na malym zbiorze syntetycznym.
3. Dodac checksumy artefaktow eksportu, wersjonowanie modelu i opcjonalny podpis HMAC manifestu.
4. Ograniczyc lub przeniesc notebooki poza glowna sciezke produkcyjna.
