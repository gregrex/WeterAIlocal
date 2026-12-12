# WeterAIlocal — cel workera

## Źródło i katalog roboczy

Produkt: pipeline ML / klasyfikator obrazów. Lokalny Python/PyTorch: audyt i czyszczenie obrazów chorób królików, trening i CLI; statyczne HTML to raporty, nie wieloużytkownikowy serwis.
Źródło: D:\Projects\WeterAIlocal
Katalog workera: izolowany klon Git w D:\Projects\_worktrees\local-codex\WeterAIlocal-db742fcf\<Worker>-<run-id>; ścieżka wewnątrz kontenera: /workspace.
Stan bazowy: branch main, HEAD 952e08a, niezapisane pozycje właściciela przed plikami portfolio 1, upstream ahead 1, behind 0, ostatni commit 2026-11-22 — chore: synchronize workspace changes and cleanup repository state.
Rekomendowany worker: RTX — iteracyjna implementacja i szybsza pętla lokalna, model q4. Właściciel może wybrać AMD lub RTX.

## Stan, dowody i ograniczenia

Nie deklarować diagnozy klinicznej na podstawie samego accuracy i wygenerowanego demo_report.html.

W tej turze sprawdzono strukturę, stan Git oraz obecność instrukcji, dokumentacji i katalogów testów. Nie uruchomiono budowy, testów Docker, emulatora, agentów ani publikacji. Wykryte ścieżki: instrukcje/dokumenty: README.md, docker_dev/README.md, notebooks/README.md; manifesty: Dockerfile, docker-compose.yml, docker_dev/Dockerfile, requirements.txt; testy (nazwy/ścieżki, bez uruchomienia): 03_gotowe_do_treningu/test/myksomatoza/000.jpg, 03_gotowe_do_treningu/test/odgniecenia/000.jpg, 03_gotowe_do_treningu/test/swierzbowiec_uszny/000.jpg, 03_gotowe_do_treningu/test/wady_zgryzu/000.jpg, 03_gotowe_do_treningu/test/zdrowy/000.jpg, _AUDYT_PORZADKOWANIA/TESTY_PO.md, _AUDYT_PORZADKOWANIA/TESTY_PRZED.md, docs/06_STRATEGIA_TESTOW.md.

Materiały do odczytu:
- README.md
- pelenopis.md
- plandokonczenia.md
- braki.md
- docs/
- tests/

## Najbliższy osiągalny cel

Zweryfikować zgody, etykiety i rozłączność zwierząt pomiędzy splitami

Przed zmianą przeczytaj AGENTS.md, README, aktualne statusy, historię i istniejące testy. Jeśli aktualny kod przeczy temu skrótowi, zachowaj dowody i zgłoś rozbieżność.

## Kryteria ukończenia

1. Cel został osiągnięty na podstawie zmienionych plików i zapisanych dowodów.
2. Uruchom testy kodu w izolowanym worker Docker. Jeśli test wymaga osobnego Docker daemon lub Compose usług, zapisz dokładną bezpieczną komendę i zgłoś blokadę; nie montuj Docker socket. Dla Androida użyj emulatora dostępnego w izolacji; jeśli go brak, zapisz blokadę. Nie deklaruj nieuruchomionego testu.
3. Zapisz pliki, komendy walidacji, wyniki, ograniczenia i commit. Commituj wyłącznie własne zmiany.
4. Worker kończy raportem Status: COMPLETE dopiero po kryteriach; przy IN_PROGRESS/BLOCKED host publikuje wyłącznie gałąź roboczą. Hostowy uruchamiacz pobiera aktualny upstream, scala i pushuje gałąź produktu tylko gdy status jest COMPLETE, źródłowy worktree jest czysty i fast-forward jest bezpieczny. Przy zmianach właściciela albo konflikcie zostaw gałąź i zgłoś pytanie. Nie używaj force-push.
5. Dla web/backend przygotuj publikację na skonfigurowanym VPS wraz z rollbackiem; nie wykonuj nieznanego skryptu wdrożeniowego z hosta. Brak zatwierdzonego celu VPS oznacza blokadę i prośbę do kierownika o dokładny cel/komendę. Dla aplikacji mobilnej użyj emulatora. Produkcja, zakup lub wysyłka danych wymagają osobnej zgody.

## Ocena opłacalności i potencjalnych zysków

- Wstępny nakład do kandydata produkcyjnego: Wstępny przedział do kandydata produkcyjnego: 45–120 osobodni (około 2–6 osobomiesięcy), przy założeniu 1 doświadczonego wykonawcy pracującego 20 dni/miesiąc. Zakres ma niepewność co najmniej ±50%, pochodzi ze strukturalnej oceny portfolio z 15.11.2026 i nie uwzględnia czasu oczekiwania na umowy, sprzęt, treści, prawników ani klientów.
- Uproszczony model przychodu do sprawdzenia: nieustalony; najpierw potwierdzić odbiorcę, cenę i sposób dostarczenia.
- Potencjalny zysk pieniężny: obecnie nie da się go wiarygodnie wyliczyć z dostępnych lokalnych dowodów. Nie znaleziono potwierdzonej liczby klientów, ceny, konwersji, kosztu pozyskania ani kosztu miesięcznej obsługi. Nie przedstawiaj wymyślonej kwoty jako prognozy.
- Wymagane w tej pracy: przygotować scenariusze 12-miesięczne niski/bazowy/wysoki. Koszt inwestycji = osobodni do produkcji × pełny koszt osobodnia + jednorazowe koszty uruchomienia. Zysk netto w 12 miesięcy = przychód × marża kontrybucyjna − CAC nowych klientów − koszty stałe usług/hostingu/licencji/supportu − koszt inwestycji. ROI = zysk netto / koszt inwestycji. Próg rentowności licz jako (koszt inwestycji + koszty stałe horyzontu) / (kontrybucja na płacącego klienta − CAC na nowego klienta), tylko jeśli mianownik jest dodatni. Okres zwrotu = koszt inwestycji / miesięczny zysk operacyjny po kosztach zmiennych i stałych, tylko gdy zysk jest dodatni. Podaj źródła ceny, popytu, marży, CAC, kosztów i stawki pracy; oznacz założenia, policz widełki i sensitivity. Nie wymyślaj liczb; gdy brakuje stawki właściciela, poproś kierownika lub pokaż wynik jako funkcję zmiennej. Do sensitivity można użyć wyłącznie jako zewnętrznego benchmarku 1 000–1 300 PLN netto/dzień dla senior B2B w Polsce, z rozbiciem na technologię i cytowaniem [ITDS 2025–2026](https://itds.pl/news/developer-salary-poland/). Benchmark nie jest kosztem właściciela, nie zawiera VAT ani całkowitego narzutu pracodawcy i nie wycenia designu, treści, prawników, marketingu, sprzętu ani operacji.
- Jeśli brakuje dowodów popytu lub kosztów, status opłacalności ustaw jako nierozstrzygnięty, zapisz wnioski do Sprawy projektu i zapytaj kierownika o brakujące dane. Nie kupuj usług ani nie kontaktuj klientów.
- Bramka inwestycyjna: pełną produkcję rekomenduj tylko przy dodatnim bazowym zysku netto 12m opartym na dowodach cen, popytu i kosztów. Jeśli scenariusz bazowy jest ujemny lub kluczowe dane są niepotwierdzone, nie rozszerzaj nakładu; przedstaw kierownikowi ograniczoną walidację, pivot albo wstrzymanie inwestycji. Kontynuuj wyłącznie prace, które w istniejącym zakresie redukują niepewność bez zakupów, kontaktu z klientami lub wdrożenia.

## Walidacja i stop

Kontynuuj cel do spełnienia kryteriów albo rzeczywistej blokady. Po zgłoszeniu blokady zapisz pytanie i zakończ turę. Nie nadpisuj zmian właściciela, nie stage’uj całego repo i nie dołączaj sekretów.
YOLO działa wyłącznie w kontenerze z kopią tego projektu i jego własnym katalogiem sesji. Kontener ma wyłącznie lokalny Responses API przez proxy; nie montuj pełnego katalogu kierownika.
Sprawy, logi, odpowiedzi i sesje pod D:\AI-Management\kierownik\Sprawy\WeterAIlocal-db742fcf oraz Sesje\WeterAIlocal-db742fcf nie należą do commitu produktu. Host publikuje je po sesji. Do workera trafia wyłącznie jego katalog sesji; niezapisane zmiany właściciela nie trafiają do kopii.
GOAL.md i Start-Codex.ps1 są plikami portfolio przeznaczonymi do osobnego commitu, aby były dostępne w kopii Git. Przed tym commitem treść GOAL jest przekazywana promptem uruchamiacza.

## Komunikacja i historia

Worker zapisuje WORKER_STATUS.md, WORKER_CHANGES.md i osobne Markdown dla każdego pytania w swoim /session. Host publikuje status, historię zmian i pytania do D:\AI-Management\kierownik\Sprawy\WeterAIlocal-db742fcf. Pytanie zawiera unikalny ID, projekt, worker, ID sesji, status, treść, opcje, rekomendację i dowody. Odpowiedź kierownika trafia do osobnego pliku ID.answer.md. Przy wznowieniu dokładnego ID sesji uruchamiacz przekazuje ostatni status i odpowiedź; historię zachowuje.



