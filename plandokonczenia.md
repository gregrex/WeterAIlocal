<!-- PORTFOLIO-AUDIT-START -->
# WeterAIlocal — plan ukończenia

Stan planu: 2026-11-15. Typ: pipeline ML / klasyfikator obrazów. Ocena wyjściowa: 40% — szacunek ukończenia zakresu docelowego, z niepewnością około ±15 punktów procentowych (dla koncepcji i archiwów ±25).

Najważniejsza luka: Nie deklarować diagnozy klinicznej na podstawie samego accuracy i wygenerowanego demo_report.html.

## Kolejność prac

1. Potwierdzić aktualny zakres na podstawie [pelenopis.md](pelenopis.md) i aktywnych instrukcji projektu. Zapisać kryteria odbioru oraz wskazać bieżącą rewizję źródeł lub wersję materiałów. Rozbieżne historyczne deklaracje ukończenia rozstrzygać aktualnym dowodem.

2. Zweryfikować zgody, etykiety i rozłączność zwierząt pomiędzy splitami.

3. odtworzyć trening i pomiar na niezależnym zbiorze.

4. odebrać CLI, niepewność/out-of-distribution i przeniesienie modelu na czysty komputer.

5. Potwierdzić dostępność zasobów z [braki.md](braki.md), prawa do publikowanej treści i sposób przekazania konfiguracji. Koszty i wymagania usług ustalić dla wybranego wariantu; nie kupować usług wyłącznie na podstawie obecności ich nazwy w starym planie.

6. Przygotować powtarzalną procedurę budowy lub odtworzenia materiału. Dla programu sprawdzić główny scenariusz, błędne dane, przerwanie operacji i ponowne uruchomienie; dla zbioru lub dokumentacji sprawdzić kompletność, pochodzenie i poprawność odnośników. Wyniki zapisać jako aktualne dowody, oddzielając symulację od testu na docelowym sprzęcie.

7. Przygotować właściwą formę wydania: paczkę, instalator, usługę, zbiór lub dokumentację. Dołączyć instrukcję dla odbiorcy, wersję, znane ograniczenia i sposób zgłaszania problemów. Jeśli produkt przechowuje dane, odebrać również kopię i odtworzenie; jeśli działa jako usługa, sprawdzić monitoring i wycofanie wydania.

8. Wykonać odbiór na czystym środowisku docelowym: nowy użytkownik przechodzi podstawowy scenariusz bez pomocy autora, dane i postęp są poprawne, a błędy mają zrozumiałą obsługę. Zapisać wersję, środowisko, wynik i pozostałe ograniczenia. Dopiero po odbiorze oznaczyć wydanie jako produkcyjne.

## Zasada odbioru

Ten plan opisuje prace do wykonania, a nie potwierdza ich realizacji. Zachować kolejkę i bramki wymagane przez lokalne AGENTS.md; zmiany funkcjonalne wymagają osobnej realizacji w projekcie. Nie publikować archiwów, danych ani modeli bez ustalonych uprawnień.
<!-- PORTFOLIO-AUDIT-END -->
