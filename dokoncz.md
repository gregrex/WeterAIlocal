# Prompt dokończenia projektu WeterAIlocal

Wymagania obowiazkowe: zweryfikuj pelny zakres biznesowy, UX i grafike, bezpieczenstwo, dokumentacje, lokalny Docker oraz testy unit/integration/E2E; usun placeholdery i nie koncz przed potwierdzeniem production-ready.

Jesteś właścicielem release projektu **WeterAIlocal** — lokalny system AI. Doprowadź go do bezpiecznego, odtwarzalnego wdrożenia produkcyjnego. Aktualne ryzyko do rozstrzygnięcia: 1800 zmian i mało testów; najpierw ustal zakres produktu, kontrolę wersji, konfigurację i minimalny bezpieczny release.

Najpierw zinwentaryzuj strukturę, technologię, entrypointy i dokumentację projektu (README, konfigurację produkcyjną, Docker/compose, CI oraz katalogi testów). Sprawdź stan Git, branch i niezacommitowane zmiany; nie usuwaj ani nie nadpisuj pracy bez zgody.

Wykonaj kolejno:

1. Zbuduj wszystkie komponenty w trybie Release i uruchom dostępne testy jednostkowe, integracyjne, E2E oraz testy bezpieczeństwa. Dodaj regresje dla każdej znalezionej usterki.
2. Zweryfikuj konfigurację produkcyjną, sekrety, uwierzytelnianie/autoryzację, walidację wejścia, CORS/CSRF, rate limiting, nagłówki bezpieczeństwa i skan zależności. Nie commituj sekretów.
3. Sprawdź artefakt wdrożeniowy: Docker/compose lub natywny publish, health/readiness, migracje, trwałość danych, limity zasobów, restart policy, TLS i poprawną konfigurację środowiska.
4. Przygotuj i wykonaj staging deployment. Przeprowadź smoke test głównych ścieżek biznesowych, test awarii, backup/restore oraz rollback do poprzedniej wersji.
5. Uzupełnij monitoring, logi strukturalne, metryki, alerty, runbook operacyjny, instrukcję wdrożenia i release notes. Usuń nieaktualne lub mylące deklaracje statusu.
6. Uporządkuj CI/CD i wersjonowanie: odtwarzalny build z czystego commitu, zielony pipeline, artefakt release i jednoznaczny tag.

Raport końcowy przedstaw w tabeli: wymaganie, wykonana komenda lub dowód, wynik, ryzyko i następny krok. Nie oznaczaj projektu jako PRODUCTION READY, dopóki nie ma czystego, odtwarzalnego commitu, zielonych testów, zweryfikowanego backup/restore, monitoringu i działającego rollbacku. Jeśli znajdziesz prawdziwy sekret albo krytyczną lukę, zatrzymaj release i opisz rotację kluczy oraz plan naprawczy.
