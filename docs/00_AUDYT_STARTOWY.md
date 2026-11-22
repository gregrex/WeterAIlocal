# Audyt startowy i stan koncowy

## Rzeczywista architektura produktu

Projekt jest lokalnym pipeline'em ML/CLI do klasyfikacji chorob krolikow na podstawie obrazow. Repozytorium **nie** jest aplikacja webowa ani systemem z kontami uzytkownikow, backendem HTTP, baza danych czy panelem administratora. Warstwa produktu i UX to:

- skrypty CLI (`audit_data.py`, `clean_data.py`, `demo.py`, `predict.py`, `doctor.py`),
- artefakty JSON,
- statyczny dashboard release'u `demo_report.html`,
- statyczny landing/demo page `landing_page.html`.

To ograniczenie jest celowe i zgodne z obecna architektura. Produkcyjna gotowosc zostala doprowadzona **w granicach tego produktu**, bez dopisywania sztucznych warstw SaaS.

## Co wykazal audyt startowy

### Dzialalo

1. audyt, czyszczenie, trening, eksport i inferencja CLI,
2. manifest artefaktu i bezpieczne ladowanie modelu,
3. testy jednostkowe, integracyjne i smoke test CLI,
4. podstawowy CI,
5. Docker / Compose,
6. generowanie statycznego dashboardu i landing page.

### Wymagalo domkniecia

1. niespojna walidacja katalogow poza `DemoConfig`,
2. ryzyko traversal / overlap dla wejsc CLI i katalogow roboczych,
3. zbyt optymistyczny healthcheck artefaktow,
4. nieodtworzony, niepewny release bundle,
5. zbyt slaby baseline treningowy, ktory nie przechodzil quality gates,
6. dokumentacja opisujaca stan przejsciowy zamiast finalnego.

## Co zostalo dowiezione

### Bezpieczenstwo i spojnosc

1. utwardzenie walidacji sciezek i katalogow we wszystkich istotnych wejsciach CLI,
2. zachowanie ochrony przed traversal oraz destrukcyjnym overlapem katalogow,
3. walidacja artefaktow release'u przez `doctor.py` z rozroznieniem:
   - artefakt technicznie poprawny,
   - artefakt gotowy do promocji.

### Jakoosc modelu

1. bezpieczny preprocessing obrazow z zachowaniem proporcji,
2. mocniejsza augmentacja,
3. transfer learning oparty o `torchvision` / `resnet18`,
4. TTA-backed evaluation i inferencja,
5. produkcyjny baseline wpisany do `DemoConfig`.

### DevOps i operacyjnosc

1. jawne zaleznosci runtime: `Pillow`, `torch`, `torchvision`,
2. twardszy `Dockerfile`, Compose i `.dockerignore`,
3. odtworzony i zwalidowany release bundle w `04_wynik_eksportu`,
4. zaktualizowany README oraz dokumentacja operacyjna.

## Stan koncowy production-ready

- **testy:** `32 passed`
- **doctor:** `overall_status = ok`
- **docker build:** przechodzi
- **release bundle:** `production_ready = true`
- **metryki releasu:** `validation_accuracy = 0.7125`, `test_accuracy = 0.75`

## Ryzyka resztkowe

1. pierwszy run transfer learningu moze pobrac wagi `resnet18` do lokalnego cache PyTorch,
2. ONNX pozostaje opcjonalny; zwalidowana sciezka release'owa to TorchScript,
3. podpis artefaktu jest HMAC, nie podpisem asymetrycznym,
4. produkt pozostaje lokalnym pipeline'em folderowym, wiec nie rozwiazuje problemow skali typowych dla systemow serwisowych.
