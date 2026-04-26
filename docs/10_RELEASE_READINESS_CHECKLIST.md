# Release readiness checklist

- [x] Testy `pytest` przechodza lokalnie
- [x] Manifest modelu jest walidowany przed ladowaniem
- [x] Sciezka artefaktu nie moze opuscic katalogu wyjscia
- [x] Inferencja waliduje prog pewnosci
- [x] Eksport i inferencja sa spojne dla TorchScript / ONNX
- [x] Istnieje jawny plik zaleznosci
- [x] Istnieje README i instrukcja bootstrapu
- [x] Istnieje lokalny smoke test CLI
- [x] Istnieje CI ze smoke testem
- [x] Artefakty maja wersjonowanie i checksumy
- [x] Artefakty moga byc opcjonalnie podpisywane kluczem spoza repo
- [x] Notebooki sa odseparowane od sciezki produkcyjnej
