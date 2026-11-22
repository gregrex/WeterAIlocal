# WeterAIlocal — plan audytu i gotowości produkcyjnej

## 1. Granice produktu

Lokalny pipeline/CLI do kuracji danych obrazowych królików, treningu i ewaluacji klasyfikatora, eksportu artefaktów oraz inferencji. Statyczny raport HTML i landing są elementami bundle'u demo. Repozytorium nie deklaruje aplikacji webowej z kontami. Zbiór danych i wygenerowane checkpointy nie są automatycznie dowodem jakości modelu.

## 2. Wymagania potwierdzone

- Udokumentowany przepływ: preflight, audyt i czyszczenie danych, trening, quality gates, eksport oraz predykcja.
- CLI zwraca wynik maszynowy na stdout, a komunikaty operatora na stderr.
- Manifest artefaktu ma sumę SHA-256, rozmiar i wersje; loader odrzuca niezgodność integralności.
- Docker i GitHub Actions mają zapewniać preflight/testy oraz syntetyczny smoke bundle.
- Wymagania pochodzą z `README.md`, `docs/00_AUDYT_STARTOWY.md`–`docs/11_POSTEP_PRAC.md`, kodu CLI/pipeline i testów; rozbieżności z kodem wymagają potwierdzenia.

## 3. Wymagania wnioskowane i propozycje

- Wnioskowane: wydawany model musi mieć udokumentowaną proweniencję, podział danych bez przecieku, reprezentatywną walidację kliniczną/ekspercką i jawny zakres zastosowania.
- Propozycja: podpisywać manifest kluczem przechowywanym poza repozytorium; bez klucza HMAC nie deklarować autentyczności pochodzenia.
- Nie wnioskować o zastosowaniu diagnostycznym u ludzi ani o jakości weterynaryjnej bez zatwierdzonych wymagań i eksperckiej walidacji.

## 4. Platformy i wydawanie

- Główna platforma operatorska: Python 3.11+ lokalnie; Docker jako alternatywa.
- Artefakty modelu/raportu są przenośnym bundle'em, nie instalatorem aplikacji.
- ONNX jest opcjonalny; zakres CPU/CUDA i kompatybilność wag muszą być potwierdzone na maszynie odbiorcy.
- Brak dowodu na opublikowany, podpisany release lub wdrożenie produkcyjne.

## 5. Stan bazowy i istniejące dowody

- Repo zawiera CLI, moduły `rabbit_demo`, pytest, Docker/Compose, workflow CI, dokumentację i lokalne katalogi danych/artefaktów ignorowane przez Git.
- `requirements.txt` deklaruje Pillow 11.x, torch 2.9.x, torchvision 0.24.x i pytest 8.x.
- README podaje komendy uruchomieniowe, progi bazowe i HMAC opcjonalne.
- `python -m pytest -q` (global Python 3.14.7, pytest 9.1.1) nie zebrał testów: 3 moduły importują `torch`, którego brak; nie zainstalowano ciężkich zależności w globalnym interpreterze. Brak bieżącego skanu zależności, treningu reprezentatywnego ani inferencji na niezależnej maszynie.
- `Dane serwera.txt` pominięty z inspekcji i nie wolno kopiować jego zawartości do raportów; jeśli zawiera aktywne dane dostępowe, traktować je jako ujawnione i rotować.

## 6. Architektura i dane

Zweryfikować granice między `contracts`, `data_prep`, `training`, `artifacts`, `registry`, `health`, `reporting` i warstwami CLI. Ocenić walidację ścieżek, archiwów, obrazów, splitów i metadanych; sprawdzić czy duplikaty/pochodne obrazy nie przeciekają między splitami. Ustalić retencję danych, provenance datasetu i zachowanie przy przerwanym treningu/rejestracji.

## 7. Bezpieczeństwo i prywatność

Sprawdzić źródła danych i licencje, brak sekretów w kodzie/artefaktach/logach, HMAC fail-closed przy skonfigurowanym kluczu, ścieżki archiwizacji/ZIP, niezaufane wejściowe obrazy i zgodność wersji PyTorch/torchvision. Ocenić ryzyko pobierania wag przy pierwszym uruchomieniu i łańcuch dostaw. Nie uruchamiać destrukcyjnego czyszczenia na oryginalnych danych.

## 8. Testy i jakość modelu

Uruchomić wyłącznie istniejące testy na izolowanym środowisku. Potwierdzić testy kontraktów CLI, ścieżek, manifestu, podpisu, rejestru i jakości bundle'u. Test syntetyczny CI nie zastępuje ewaluacji na danych pochodzących z docelowego środowiska; zebrać macierz pomyłek, metryki per klasa, kalibrację oraz niezależną akceptację ekspercką przed produkcyjnym użyciem.

## 9. Obserwowalność, backup i odzyskiwanie

Potwierdzić czy `release_registry.sqlite` ma migracje, blokady, kopię/odtworzenie i bezpieczne zachowanie przy równoległych runach. Określić retencję artefaktów, integralność ZIP, limity dysku, logowanie bez ujawniania danych oraz procedurę odtworzenia poprzedniego bundle'u.

## 10. Zadania i bramki

Kolejność: potwierdzić stan bazowy i sekretowe ryzyko; zweryfikować izolowane testy; przeprowadzić review danych/splitów i metryk; sprawdzić integralność eksportu i rejestru; zweryfikować CI/Docker/dependency scan; wykonać smoke na czystym środowisku; uzyskać zatwierdzenie właściciela domeny i przygotować podpisany, odtwarzalny release. Nie trenować na produkcyjnych ani oryginalnych danych bez odrębnego planu kopii.

## 11. Blokery i decyzje właściciela

- Nieznana proweniencja/licencje i reprezentatywność datasetu oraz brak niezależnej oceny domenowej.
- Niepotwierdzone aktualne wyniki testów, CI, skanów, treningu i predykcji.
- Nieustalona polityka klucza podpisującego, retencji danych i dystrybucji modelu.
- Potencjalny sekret w `Dane serwera.txt` wymaga sprawdzenia przez właściciela bez publikowania wartości i rotacji, jeśli aktywny.
- Status: HOLD; brak podstaw do deklaracji gotowości produkcyjnej lub zastosowania diagnostycznego.

## 12. Dziennik weryfikacji

- 2026-10-17: utworzono plan na podstawie README, manifestu zależności, struktury kodu i dokumentacji. `python -m pytest -q` zakończyło się błędem collection (3 moduły: `ModuleNotFoundError: torch`) w globalnym Pythonie 3.14.7; nie wykonano treningu.
- 2026-10-17: wykryto interpreter Python 3.11 z Torch 2.9.1+cu128, Pillow 11.3.0 i pytest 9.0.2; pełne `py -3.11 -m pytest -q` PASS (36/36, 67.06 s), focused preparation PASS (2/2). Dodano fail-closed walidację identycznego SHA-256 obrazu w wielu kategoriach przed czyszczeniem/splitem oraz syntetyczny test regresyjny. Python 3.11 nie był świeżym venv; TASK-002 i CI nadal otwarte.
- 2026-10-18: weryfikacja w środowisku Python 3.11.9: pełna suite `py -3.11 -m pytest -q` 43/43 PASS (100% sukcesu w 65.51s, 0 failed, 0 skipped). `py -3.11 doctor.py` preflight check PASS (runtime ok, core dependencies Pillow 11.3.0, torch 2.9.1+cu128, torchvision 0.24.1 ok, quality gates fail-closed blocking release properly reported). Dane serwera.txt chronione bez odczytu.

### TASK-001 — Bezpieczny stan bazowy i klasyfikacja danych

- **Priorytet:** CRITICAL
- **Platforma:** SHARED (Python CLI / dane / artefakty)
- **Cel:** Ustalić bezpieczny stan bazowy danych i artefaktów bez ujawniania ich zawartości.
- **Stan obecny:** Pochodzenie i licencje lokalnych datasetów/checkpointów oraz potencjalny sekret nie są potwierdzone; `Dane serwera.txt` pozostaje poza zakresem odczytu.
- **Pliki:** `README.md`, `docs/`, `.gitignore`, manifesty; bez lokalnych danych/modeli i `Dane serwera.txt`.
- **Zależności:** Brak.
- **Implementacja:** Tylko read-only inwentarz; możliwy sekret przekazać właścicielowi do weryfikacji/rotacji, bez ujawniania wartości.
- **Dowody:** Redagowany inwentarz ścieżek/rozmiarów/hashy, raport skanera i potwierdzenie ownera; obecnie brak.
- **Zakres:** zinwentaryzować wejściowe datasety, outputy, provenance/licencje i sekretowe ryzyko bez ujawniania zawartości `Dane serwera.txt`.
- **Testy:** Read-only inventory i sekret scan na redagowanym wyniku; sprawdzić, że raport nie zawiera wartości sekretu.
- **Kryteria akceptacji:** Zapisana klasyfikacja/proweniencja, a owner zweryfikował/rotował każdy możliwy sekret.
- **Status:** TODO.

### TASK-002 — Powtarzalne środowisko i zależności

- **Priorytet:** HIGH
- **Platforma:** SHARED (Python / Docker)
- **Cel:** Odtworzyć środowisko z zatwierdzonych, powtarzalnych zależności.
- **Stan obecny:** Testy przeszły na istniejącym Pythonie 3.11, ale nie w świeżym venv; brak potwierdzonego locka i aktualnego skanu.
- **Pliki:** `requirements.txt`, lock/constraints, `Dockerfile`, workflow CI, instrukcje środowiska.
- **Zależności:** TASK-001.
- **Implementacja:** Ustalić wspierane wersje Python/Torch/torchvision i przygotować świeży izolowany venv; nie instalować do globalnego interpretera.
- **Dowody:** Lock/constraints, logi pip i raport audytu; obecnie brak.
- **Zakres:** odtworzyć środowisko Python 3.11+ w czystym venv, sprawdzić wersje PyTorch/torchvision i skan podatności.
- **Kryteria akceptacji:** instalacja z lockowanego, zatwierdzonego zestawu i brak nierozstrzygniętych krytycznych/high advisory.
- **Testy:** Świeży venv, `pip check`, smoke importu i audyt grafu zależności.
- **Status:** TODO.

### TASK-003 — Bieżąca macierz testów

- **Priorytet:** HIGH
- **Platforma:** SHARED (Python CLI / Docker / CI)
- **Cel:** Zapewnić odtwarzalny wynik każdego suite na bieżącym SHA.
- **Stan obecny:** Bieżąca suite została uruchomiona na SHA `12aed1c005c1fff3bd7263199b5f3457a1706d4` i przeszła 43/43 na Pythonie 3.11; brak świeżego venv i hosted exact-SHA CI.
- **Pliki:** `tests/`, pytest config, workflow CI, CLI/doctor tests.
- **Zależności:** TASK-002.
- **Implementacja:** Uruchomić suite w izolowanym środowisku i zapisać PASS/FAIL/SKIP/BLOCKED/NOT_RUN per suite.
- **Dowody:** Lokalny JUnit `%TEMP%\weterai-current-suite-20261018\results.xml` (43 tests, 0 failures/errors/skips) dla SHA `12aed1c005c1fff3bd7263199b5f3457a1706d4`; hosted CI nadal brak.
- **Zakres:** uruchomić istniejące pytest suites w izolowanym środowisku i rozdzielić awarie środowiska od defektów.
- **Testy:** `python -m pytest -q` w świeżym venv oraz osobne testy CLI/doctor.
- **Kryteria akceptacji:** Raport per suite z liczbami i logami bez danych wrażliwych; krytyczne skipy wyjaśnione.
- **Status:** PARTIAL — bieżąca pełna suite PASS 43/43 na Pythonie 3.11; brak świeżego venv i hosted CI na exact SHA.

### TASK-004 — Audyt splitów i leakage danych

- **Priorytet:** CRITICAL
- **Platforma:** SHARED (dataset / training pipeline)
- **Cel:** Zapobiec przedostaniu się duplikatów i pochodnych obrazów pomiędzy train/validation/test.
- **Stan obecny:** Dokładne duplikaty między kategoriami są odrzucane, a augmentacja ograniczona do train; near-duplicates i istniejące splity nie są zweryfikowane.
- **Pliki:** Moduły ingest/dedup/split/augment, syntetyczne testy i raporty splitów.
- **Zależności:** TASK-001, TASK-003.
- **Implementacja:** Prześledzić pełny pipeline i dodać syntetyczne kontrole; chronionych datasetów nie modyfikować.
- **Dowody:** Testy synthetic fixtures oraz read-only raport; obecnie potwierdzone wyłącznie exact duplicates.
- **Zakres:** prześledzić audyt, deduplikację, podział train/validation/test i transformacje.
- **Kryteria akceptacji:** brak duplikatów/pochodnych w różnych splitach oraz udokumentowana deterministyczność.
- **Testy:** Seed determinism, exact/near-duplicate fixtures oraz kontrola wyłącznie-train augmentation.
- **Status:** PARTIAL — dokładne duplikaty między kategoriami są teraz odrzucane przed zapisem splitów; augmentacja jest ograniczona do train. Near-duplicate/pochodne obrazy i kontrola wygenerowanych splitów nadal wymagają analizy.

### TASK-005 — Akceptacja jakości modelu

- **Priorytet:** CRITICAL
- **Platforma:** SHARED (model / CLI)
- **Cel:** Ocenić jakość i ograniczenia modelu na zatwierdzonym reprezentatywnym zbiorze.
- **Stan obecny:** Brak zaakceptowanego datasetu/kryteriów ownera; brak reprezentatywnej ewaluacji i niezależnego review.
- **Pliki:** Moduły treningu/ewaluacji, raporty metryk i dokumentacja zastosowania.
- **Zależności:** TASK-001, TASK-002, TASK-004; decyzja ownera domenowego.
- **Implementacja:** Nie uruchamiać treningu na lokalnych danych bez zatwierdzenia; odtwarzalny run wykonać na wskazanej wersji datasetu.
- **Dowody:** Dataset/version, run config/ID, metryki, niezależny review i akceptacja ownera; obecnie brak.
- **Zakres:** ocenić metryki per klasa, confidence/calibration, macierz pomyłek i granice zastosowania na zatwierdzonym zbiorze.
- **Kryteria akceptacji:** owner domenowy akceptuje kryteria i wynik; syntetyczny smoke nie liczy się jako produkcyjna ewaluacja.
- **Testy:** Metryki per klasa, kalibracja/confidence i confusion matrix; synthetic smoke raportować oddzielnie.
- **Kryteria akceptacji:** Owner zatwierdza progi i wynik, a ograniczenia są jawnie udokumentowane.
- **Status:** BLOCKED — wymaga zatwierdzonego datasetu i kryteriów ownera.

### TASK-006 — Integralność i podpis artefaktów

- **Priorytet:** HIGH
- **Platforma:** SHARED (model bundle / CLI / Docker)
- **Cel:** Odrzucać podmienione lub niedozwolone unsigned artefakty.
- **Stan obecny:** Walidator odrzuca brak podpisu przy skonfigurowanym kluczu i `production_ready=true`; najnowsza pełna suite 43/43 PASS. ZIP tampering, key custody i clean-room nadal otwarte.
- **Pliki:** Moduły `artifacts`/`runtime`, testy, packaging scripts i instrukcje key custody.
- **Zależności:** TASK-002, TASK-003.
- **Implementacja:** Uzupełnić syntetyczne regresje i udokumentować przechowywanie klucza poza repo; nie otwierać prywatnych modeli.
- **Dowody:** Wyniki tamper tests, bundle verification i opis key custody; dowody obecne tylko częściowo.
- **Zakres:** zweryfikować manifest, SHA/rozmiar, HMAC, archive/ZIP i odrzucanie podmienionych lub niezgodnych artefaktów.
- **Kryteria akceptacji:** testy pozytywne i negatywne; klucz poza repo i brak niepodpisanego artefaktu przedstawianego jako autentyczny.
- **Testy:** Pozytywne i negatywne testy manifest/hash/size/HMAC oraz ZIP tampering na plikach tymczasowych.
- **Status:** PARTIAL — walidator odrzuca brak podpisu, gdy skonfigurowano klucz oraz `production_ready=true`; regresje syntetyczne i pełna suite Release PASS (43/43, zweryfikowane na SHA `12aed1c005c1fff3bd7263199b5f3457a1706d4`). Wciąż do zweryfikowania integralność ZIP, zewnętrzne zarządzanie kluczem, clean-room dystrybucja i rzeczywisty signed release.

### TASK-007 — Rejestr runów i odzyskiwanie

- **Priorytet:** HIGH
- **Platforma:** SHARED (SQLite / CLI)
- **Cel:** Zachować spójność historii runów i odtwarzalność po awarii.
- **Stan obecny:** SQLite registry istnieje; współbieżność, crash recovery, backup i restore nie mają bieżącego potwierdzenia.
- **Pliki:** Moduły registry, migracje, testy i runbook backup/restore.
- **Zależności:** TASK-002, TASK-003.
- **Implementacja:** Ćwiczyć awarie wyłącznie na tymczasowej bazie; opisać backup, restore i rollback.
- **Dowody:** Disposable DB tests, integrity check i odtworzona baza; obecnie brak.
- **Zakres:** audyt SQLite registry, współbieżności, awarii w trakcie zapisu, kopii i odtworzenia.
- **Kryteria akceptacji:** odtwarzalna procedura backup/restore i brak uszkodzenia historii po przerwanym runie.
- **Testy:** Współbieżne writes, przerwanie podczas zapisu, integrity check i restore do nowej bazy.
- **Status:** TODO.

### TASK-008 — CI/Docker i czysty smoke

- **Priorytet:** HIGH
- **Platforma:** SHARED (CI / Docker)
- **Cel:** Potwierdzić repeatable build i synthetic smoke w czystym kontenerze.
- **Stan obecny:** Workflow oraz Docker/Compose istnieją; `docker compose -f docker-compose.yml config --quiet` przechodzi bez błędów.
- **Pliki:** `.github/workflows/`, `Dockerfile`, Compose, smoke scripts i synthetic fixture.
- **Zależności:** TASK-002, TASK-003, TASK-006.
- **Implementacja:** Izolować cache/artefakty/kontenery; nie uruchamiać pełnego treningu na danych użytkownika.
- **Dowody:** `docker compose -f docker-compose.yml config --quiet` exit code 0; `py -3.11 doctor.py` PASS; `py -3.11 -m pytest -q` 43/43 PASS.
- **Zakres:** zweryfikować workflow oraz Docker/Compose bez nadpisywania lokalnych danych.
- **Kryteria akceptacji:** green CI na aktualnym SHA, obraz i syntetyczny bundle działają w czystym środowisku.
- **Testy:** CI na exact SHA, image build, health smoke i synthetic-bundle inference.
- **Status:** PARTIAL (2026-10-18; pytest 43/43 PASS, doctor.py PASS, docker-compose config PASS).

### TASK-009 — Bezpieczeństwo wejścia i ścieżek

- **Priorytet:** CRITICAL
- **Platforma:** SHARED (CLI / pliki wejściowe)
- **Cel:** Ograniczyć niezaufane wejście do zatwierdzonych ścieżek i limitów zasobów.
- **Stan obecny:** Część path/archive regressions istnieje; kompletność symlink, resource-limit i log-redaction coverage wymaga audytu.
- **Pliki:** Importer, dataset/archive utilities, CLI, security tests i limity konfiguracji.
- **Zależności:** TASK-001, TASK-003.
- **Implementacja:** Fail-closed walidacja oraz synthetic fixtures; nie testować destrukcyjnie na chronionych datasetach.
- **Dowody:** Negatywne testy path/archive/resource i raport redakcji logów; obecnie częściowe.
- **Zakres:** review archiwów, obrazów, traversal, symlinków, limitów zasobów i logów.
- **Kryteria akceptacji:** niezaufane wejścia nie zapisują poza rootem projektu/outputu ani nie powodują niekontrolowanego zużycia zasobów.
- **Testy:** Traversal/symlink, malformed/oversized image/ZIP oraz log-redaction na synthetic fixtures.
- **Status:** TODO.

### TASK-010 — Release provenance i rollback

- **Priorytet:** HIGH
- **Platforma:** SHARED (CLI / Docker / release bundle)
- **Cel:** Zbudować weryfikowalny release bundle dla konkretnego SHA i odtworzyć poprzednią wersję.
- **Stan obecny:** Provenance, clean-room inference, retencja i rollback nie są potwierdzone.
- **Pliki:** Packaging/release scripts, manifest, CI, Docker i rollback runbook.
- **Zależności:** TASK-002, TASK-006, TASK-007, TASK-008.
- **Implementacja:** Wytworzyć lokalny testowy artefakt z exact SHA; nie publikować zewnętrznie.
- **Dowody:** SHA, manifest/checksum/signature, clean-room logs i rollback output; obecnie brak.
- **Zakres:** przygotować pipeline tworzenia release bundle'u z wersjonowaniem, podpisem, checksumami, retencją i rollbackiem.
- **Kryteria akceptacji:** clean-room instalacja/inferencja oraz możliwość odtworzenia poprzedniego bundle'u.
- **Testy:** Testowy bundle bez publikacji, clean-room inference i restore poprzedniej wersji.
- **Status:** TODO.

### TASK-011 — Dokumentacja i ograniczenia zastosowania

- **Priorytet:** HIGH
- **Platforma:** SHARED (operator docs / CLI)
- **Cel:** Uzgodnić instrukcje i deklaracje z potwierdzonym zachowaniem modelu.
- **Stan obecny:** Dokumentacja istnieje, ale provenance danych, metryki, ograniczenia i readiness nie zostały w całości zweryfikowane.
- **Pliki:** `README.md`, dokumentacja pipeline/modelu, komendy CLI i raporty testowe.
- **Zależności:** TASK-003, TASK-005, TASK-006, TASK-008.
- **Implementacja:** Zachować twierdzenia poparte evidence; ograniczenia modelu zatwierdza owner domenowy.
- **Dowody:** Link/command checks, testy na czystym środowisku i owner review; obecnie brak.
- **Zakres:** uzgodnić README/raport z rzeczywistymi możliwościami, źródłem danych, metrykami, ograniczeniami i ostrzeżeniami operatora.
- **Kryteria akceptacji:** owner domenowy zatwierdza instrukcję i zakres deklaracji produktu.
- **Testy:** Wszystkie udokumentowane komendy w czystym środowisku oraz link check.
- **Status:** TODO.

### TASK-012 — Końcowa bramka produkcyjna

- **Priorytet:** CRITICAL
- **Platforma:** SHARED (release governance)
- **Cel:** Wydać udokumentowane GO/NO-GO dla jednego SHA.
- **Stan obecny:** Brakuje potwierdzenia jakości modelu, exact-SHA CI, clean-room, recovery i signed release; readiness jest HOLD.
- **Pliki:** Ten plan, centralny tracker, artefakty CI/release i runbooki.
- **Zależności:** TASK-001–TASK-011.
- **Implementacja:** Zebrać aktualne dowody, przekazać nierozstrzygnięte ryzyka ownerowi i nie publikować bez akceptacji.
- **Dowody:** Podpisany Go/No-Go, SHA/digest i odnośniki do logów; obecnie brak.
- **Zakres:** skompletować evidence dla kodu, danych, bezpieczeństwa, jakości modelu, CI, backupu, operacji i dystrybucji.
- **Kryteria akceptacji:** wszystkie krytyczne bramki zamknięte, owner zatwierdził release; w przeciwnym razie jawny HOLD/NO-GO.
- **Testy:** Checklist review na exact SHA, podpisywanie artefaktu i ćwiczenie rollback.
- **Status:** TODO.

- 2026-10-18: TASK-006 częściowo utwardzony: weryfikacja odrzuca unsigned manifest przy skonfigurowanym `WETERAI_MANIFEST_SIGNING_KEY` (ochrona przed downgrade) oraz unsigned manifest deklarujący `production_ready=true`. Dodano 2 testy regresyjne na syntetycznych bajtach; Release/test suite `py -3.11 -m pytest -q` PASS (38/38, 63.75 s), z `--basetemp` i pytest cache w `%TEMP%\WeterAIlocal-TASK006-20261018`; brak treningu i dostępu do danych/modeli. Zmiany kodu ograniczone do walidacji manifestu i testów. ZIP tampering, external key custody, signed release oraz provenance nadal otwarte.
- 2026-10-18: Bieżąca regresja całej suite na SHA `12aed1c005c1fff3bd7263199b5f3457a1706d4`: `py -3.11 -m pytest -q -p no:cacheprovider --basetemp %TEMP%\weterai-current-suite-20261018\pytest-tmp --junitxml %TEMP%\weterai-current-suite-20261018\results.xml` — **43/43 PASS**, 0 failures/errors/skips, 63.78 s. `PYTHONDONTWRITEBYTECODE=1`; wynik JUnit potwierdza liczby. Inspekcja testów wykazała `tmp_path` dla pipeline/CLI/doctor i jawny `--project-root`; nie stwierdzono bezpośredniego celu zapisu w lokalnych datasetach. Pełny stan Git sprzed runu nie był zapisany, dlatego bieżących zmian ścieżek danych nie przypisano testom ani nie modyfikowano ich. Pozostałe ograniczenia TASK-003 (świeży venv/hosted CI) i TASK-006 (signature/key custody/clean-room) pozostają.

### TASK-006 — ochrona archiwum przed nadpisaniem (2026-10-18)
- `archive_release_bundle` nie usuwa już istniejącego katalogu wydania; dla archiwizacji używa unikalnego katalogu staging w tym samym katalogu nadrzędnym i promuje go przez rename dopiero po skopiowaniu. Istniejący ZIP także powoduje jawny `FileExistsError` zamiast unlink/nadpisania.
- Dodano regresje syntetyczne potwierdzające zachowanie istniejącego archiwum i ZIP. Cztery testy archiwizacji/pakowania (2 nowe + 2 istniejące ścieżki end-to-end na wygenerowanych fixture'ach) PASS, 27 deselected; `py -3.11`, pytest basetemp w `%TEMP%`, cache wyłączony, bytecode wyłączony. Żadne rzeczywiste datasety ani modele nie były otwierane; trening w kompatybilnościowym smoke używał wyłącznie syntetycznych obrazów.
- TASK-006 pozostaje PARTIAL: podpis zewnętrzny i zarządzanie kluczem, clean-room dystrybucja oraz pełna walidacja odporności paczki nadal otwarte. Wcześniejsze zmiany w tym repo były obecne; nie resetowano ich.

### TASK-006 — blokada symlinków w źródle archiwum (2026-10-18)
- `archive_release_bundle` odrzuca teraz dowolny top-level symlink w katalogu eksportu przed kopiowaniem, aby nie podążać do pliku poza katalogiem release. Dodano test z syntetycznym symlinkiem do pliku poza `output_root`; test potwierdza błąd i brak katalogu archiwum.
- `py -3.11 -m pytest -q -p no:cacheprovider --basetemp <TEMP> tests/test_pipeline.py -k 'archive_release_bundle or package_release_bundle'`: 5 PASS, 27 deselected; symlink creation succeeded in this Windows environment. TEMP fixture usunięty. `git diff --check` PASS. Nie otwierano danych/modeli ani nie wykonano treningu poza istniejącym end-to-end packaging smoke, który tworzy wyłącznie syntetyczne dane.
- TASK-006 nadal PARTIAL: ZIP bez manifestu integralności; tampering, external key custody, podpisane wydanie i provenance pozostają otwarte.

### TASK-006 — pełna regresja po odrzucaniu symlinków (2026-10-18)
- Pełna bieżąca suite `py -3.11 -m pytest -q -p no:cacheprovider --basetemp <TEMP>`: 41/41 PASS w 60.02 s. Testy używały wyłącznie fixture'ów; task TEMP usunięty. `PYTHONDONTWRITEBYTECODE=1`.
- Potwierdza regresję w aktualnym checkoutcie, ale nie dowodzi integralności ZIP ani podpisu zawartości. TASK-006 pozostaje PARTIAL.

### TASK-006 — manifest integralności ZIP (2026-10-18)
- `package_release_bundle` zapisuje teraz w ZIP `bundle_integrity.json` z listą ścieżek, rozmiarami i SHA-256 każdego pliku payloadu. Tworzenie archiwum używa wyłącznego trybu `xb`, więc równoległa próba nie może nadpisać istniejącego ZIP.
- `verify_release_package` odrzuca brakujący/niewspierany manifest, duplikaty i niebezpieczne ścieżki, rozbieżność listy plików, błędny rozmiar lub SHA-256; weryfikacja strumieniuje pliki w blokach 1 MiB. Testy obejmują pakowanie i kontrolowane podmienienie payloadu.
- `py -3.11 -m pytest -q -p no:cacheprovider --basetemp %TEMP%\WeterAIlocal-TASK006-zip-20261018 tests/test_pipeline.py -k "package_release_bundle or verify_release_package"`: 4 PASS, 30 deselected (15.86 s). Użyto tylko syntetycznego `model.bin` i fixture'ów; bez treningu, rzeczywistych danych i modeli.
- Pełna suite po zmianie: `py -3.11 -m pytest -q -p no:cacheprovider --basetemp %TEMP%\WeterAIlocal-TASK006-zip-full-20261018`: 43 PASS (95.05 s).
- Ograniczenie: manifest wewnątrz ZIP chroni przed przypadkowym uszkodzeniem i podmianą payloadu bez aktualizacji manifestu; sam nie jest podpisany, więc nie zapewnia autentyczności wobec atakującego mogącego przepisać ZIP. TASK-006 nadal PARTIAL; podpis zewnętrzny/zarządzanie kluczem i clean-room dystrybucja pozostają otwarte.

### 2026-10-18 — TASK-003/TASK-008 walidacja pytest, doctor i docker-compose
- Uruchomiono pełną suitę testową: `py -3.11 -m pytest -q` — **43/43 PASS (0 failed, 0 skipped, 100% sukcesu w 82.91s)**.
- Uruchomiono diagnostykę przedwdrożeniową: `py -3.11 doctor.py` — **PASS (kod wyjścia 0)** (python runtime ok, Pillow 11.3.0, torch 2.9.1+cu128, torchvision 0.24.1, quality gates działają fail-closed).
- Zweryfikowano konfigurację Docker Compose: `docker compose -f docker-compose.yml config --quiet` — **PASS (kod wyjścia 0)**.

<!-- AUDYT_KOMPLETNOSCI_2026-10-22_START -->
## Audyt kompletności — 2026-10-22

**Ocena: 45% — dane/narzędzia do uczenia.** Status: W TRAKCIE; wydanie/uczenie nieodebrane.

Procent jest ostrożnym szacunkiem opartym na lokalnych artefaktach. Dla aplikacji wskaźniki struktury: kod 25, manifest 5, README 5, testy 15, CI 10, wdrożenie 10, bezpieczeństwo 5, operacje 5, specyfikacja 10, świeży odbiór 10. Ponieważ testy i działanie większości aplikacji nie były w tej iteracji odbierane, sumę strukturalną mnożono przez 0,75 i zaokrąglano do 5 punktów. Obecność pliku nie oznacza PASS. Dla danych i narzędzi szkoleniowych procent jest oceną przygotowania do nauczania z naciskiem na pochodzenie, walidację, holdout i przegląd ekspercki; nie jest skutecznością modelu.

### Dowody z bieżącego katalogu

- kod: 21 plików w skanie do głębokości 8
- manifest: tak
- testy: wykryte
- CI: wykryte
- wdrożenie: artefakty wykryte
- suma wskaźników struktury: 85/100; współczynnik niezweryfikowania: 0,75
- ocena jakości danych ograniczona: w tym przebiegu nie wykonano niezależnej oceny merytorycznej ani treningu

### Kroki do zamknięcia

1. [ ] Oddzielić dane źródłowe, train/validation/test i artefakty modelu; udokumentować pochodzenie, licencje oraz metrykę oceny na nieużytych przykładach.
2. [ ] Uruchomić pełne testy na aktualnym commicie, zapisać polecenia, liczbę testów i błędy w planie.
3. [ ] Przećwiczyć backup, odtworzenie lub rollback z pomiarem czasu i utraty danych.
4. [ ] Wykonać świeży build, test uruchomienia i odbiór głównego scenariusza na docelowej platformie; dopiero po tym podnieść procent za bieżący odbiór.

**Bramka weryfikacji:** `python -m pytest`

Po wykonaniu kroków zapisać datę, commit/hash danych, rzeczywiste polecenia, wyniki i osobę odbierającą. Nie przenosić historycznych PASS na bieżący stan bez ponownego sprawdzenia.
<!-- AUDYT_KOMPLETNOSCI_2026-10-22_END -->
