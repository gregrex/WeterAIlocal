# Standardy UX

## Zakres

Projekt nie ma UI web/mobile. Standardy UX dotycza CLI i generowanych raportow.

## Zasady

1. Kazdy skrypt CLI powinien zwracac jednoznaczny naglowek stanu i czytelny JSON.
2. `stdout` powinien pozostac stabilny dla automatyzacji, a komunikaty operatorskie i wskazowki powinny trafic na `stderr`.
3. Komunikaty bledow powinny jasno wskazywac, czy problem dotyczy:
   - konfiguracji,
   - danych wejsciowych,
   - srodowiska uruchomieniowego,
   - artefaktow modelu.
4. Skrypty nie powinny ukrywac bledow zaleznosci opcjonalnych ani maskowac nieoczekiwanych bledow programistycznych.
5. Artefakty JSON powinny miec stabilny format i klucze.
6. Po sukcesie CLI powinno podawac skrot wyniku i sensowny nastepny krok.
7. Dokumentacja uruchomienia powinna prowadzic uzytkownika po kolei: audit -> cleaning -> demo -> predict.
8. Jezeli raport moze byc wygodniej czytany wizualnie niz w JSON, nalezy generowac lekki statyczny HTML bez zaleznosci frontendowych.
