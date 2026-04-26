# Standardy walidacji

## Konfiguracja

- wszystkie pola liczbowe w `DemoConfig` musza byc dodatnie
- `validation_split + test_split < 1`
- progi jakosci i pewnosci musza byc w zakresie `0..1`

## Dataset

- pliki obrazow musza przechodzic `PIL.Image.verify()`
- duplikaty wykrywane sa po SHA-256
- konflikt miedzy kategoriami skutkuje odrzuceniem wszystkich konfliktujacych kopii
- przed przygotowaniem splitow kazda kategoria musi istniec i miec co najmniej `clean_samples_per_class` unikalnych poprawnych obrazow

## Manifest eksportu

- root JSON musi byc obiektem
- `manifest_version` musi byc wspierana wartoscia
- `classes` musi byc niepusta lista unikalnych stringow
- `image_size` musi byc dodatnim int
- `export_format` tylko `torchscript` lub `onnx`
- `model_version`, `dataset_version` i `release_id` musza byc niepustymi stringami
- `prediction_confidence_threshold` w zakresie `0..1`
- `artifact_path` musi byc sciezka relatywna i pozostawac w katalogu wyjscia
- `artifact_sha256` musi zgadzac sie z rzeczywistym plikiem modelu
- jesli manifest zawiera `signature_algorithm` i `manifest_signature`, to podpis musi byc zweryfikowany kluczem z `WETERAI_MANIFEST_SIGNING_KEY`
- rozszerzenie pliku musi zgadzac sie z `export_format`

## Inferencja

- obraz wejsciowy musi istniec
- `confidence_threshold` w zakresie `0..1`
- ONNX wymaga runtime `onnxruntime`
