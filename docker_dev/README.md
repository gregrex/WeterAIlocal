# WeterAIlocal — docker_dev

Uruchom: docker compose -f docker_dev/compose.yaml build oraz docker compose -f docker_dev/compose.yaml up -d.
Wejdź do kontenera: docker compose -f docker_dev/compose.yaml exec dev bash.
Codex i Copilot uwierzytelniaj wyłącznie wewnątrz kontenera.

SMTP z Prompty/Mail.txt: ssl0.ovh.net, port 465, SSL/TLS, użytkownik iuro@gbcom.pl.
Hasło musi pochodzić z menedżera sekretów i nie może trafić do repozytorium, obrazu ani Compose.

Antigravity: NOT AVAILABLE IN THIS CONTAINER — brak potwierdzonej oficjalnej, bezpiecznej wersji Linux CLI.
