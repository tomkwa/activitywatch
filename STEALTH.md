# Tryb stealth: instrukcja

ActivityWatch działa w tle bez ikony na pasku i bez okien. Sterujesz nim z terminala komendą `aw-stealth`.
Proces `aw-tauri` nadal widać na liście procesów. Działa na Linuksie i macOS.

## Ściąga

| Co chcesz zrobić | Komenda |
|---|---|
| Włączyć | `aw-stealth start` |
| Sprawdzić, czy działa i czy loguje | `aw-stealth status` |
| Nie logować przez 30 minut | `aw-stealth private 30` |
| Wrócić do logowania wcześniej | `aw-stealth private 0` |
| Wyłączyć | `aw-stealth stop` |
| Obejrzeć dane | otwórz <http://localhost:5600> w przeglądarce |

## Instalacja na Linuksie (Debian, Ubuntu)

Sprawdzone na Debianie 13.

1. Zainstaluj narzędzia do budowania i [Rust](https://rustup.rs/):

   ```sh
   sudo apt install git curl build-essential pkg-config nodejs npm python3 \
     libssl-dev libgtk-3-dev libwebkit2gtk-4.1-dev libayatana-appindicator3-dev \
     librsvg2-dev libsoup-3.0-dev libxdo-dev xdg-utils file
   ```

2. Pobierz tę wersję i zbuduj watcher okien:

   ```sh
   git clone --recursive -b own https://github.com/tomkwa/activitywatch
   cd activitywatch
   (cd awatcher && cargo build --release)
   mkdir -p aw-tauri/src-tauri/modules
   cp awatcher/target/release/awatcher aw-tauri/src-tauri/modules/aw-awatcher
   ```

3. Zbuduj i zainstaluj pakiet:

   ```sh
   cd aw-tauri
   make prebuild
   npm run tauri build -- --bundles deb --config '{"bundle":{"resources":{"modules/":"modules/"}}}'
   sudo apt install ./src-tauri/target/release/bundle/deb/*.deb
   cd ..
   ```

4. Dodaj komendę `aw-stealth`:

   ```sh
   mkdir -p ~/.local/bin
   install -m 755 scripts/aw_stealth.py ~/.local/bin/aw-stealth
   ```

   Jeśli terminal jej nie znajduje, dopisz `export PATH="$HOME/.local/bin:$PATH"` do `~/.bashrc` lub `~/.zshrc` i otwórz nowy terminal.

## Instalacja na macOS

**Niesprawdzone.** To kroki z automatycznych buildów projektu, których nikt jeszcze nie przeszedł dla tej wersji.
Potrzebujesz Xcode Command Line Tools, Node.js, Pythona 3 i [Rust](https://rustup.rs/).

```sh
git clone --recursive -b own https://github.com/tomkwa/activitywatch
cd activitywatch
export TAURI_BUILD=true
python3 -m venv venv && source venv/bin/activate
pip install poetry==2.2.1 && poetry install
make build
make package
make dist/ActivityWatch.app
```

Przenieś `dist/ActivityWatch.app` do `/Applications` (zastąpi oficjalną wersję, jeśli ją masz) i dodaj komendę `aw-stealth` jak w kroku 4 wyżej.
Żeby zapisywały się tytuły okien, zezwól na dostęp w Ustawieniach systemowych → Prywatność i ochrona → Dostępność.

## Uruchamianie

```console
$ aw-stealth start
Started (pid 8948), dashboard: http://localhost:5600
```

- Możesz zamknąć terminal, program działa dalej.
- Po restarcie komputera albo wylogowaniu wpisz `aw-stealth start` ponownie. Sam się nie uruchamia.
- **Nie uruchamiaj `aw-tauri` z menu aplikacji.** To zwykła wersja, z ikoną na pasku.
- Najpierw zamknij oficjalne ActivityWatch, jeśli działa. Obie wersje używają portu 5600 i tej samej bazy danych.

## Tryb prywatny

```console
$ aw-stealth private 30
Running, private mode until 2026-12-22 12:30, nothing is logged
```

- Przez podany czas nie zapisuje się nic: okna, aktywność ani strony z wtyczki przeglądarki.
- Po tym czasie logowanie wraca samo.
- Ponowne `private 30` liczy 30 minut od teraz, a nie dodaje ich do poprzednich.
- Restart programu nie kończy trybu prywatnego.
- To, co zapisało się przed włączeniem, zostaje w historii. W historii widać też samą przerwę.

## Gdy coś nie działa

| Komunikat lub objaw | Co zrobić |
|---|---|
| `ActivityWatch is not running` | `aw-stealth start` |
| `already running on port 5600` | Program już działa. Jeśli to oficjalna wersja, najpierw ją zamknij. |
| `Not running (or not started with this command)` przy `stop` | Program nie działa albo uruchomiono go inaczej. Sprawdź: `pgrep -a aw-tauri` |
| `The server refused: HTTP Error 404` przy `private` | Działa oficjalna wersja, która nie ma trybu prywatnego. Zamknij ją i uruchom tę. |
| `Cannot run aw-tauri` | Program nie jest zainstalowany. Możesz też wskazać plik: `AW_TAURI=/ścieżka/aw-tauri aw-stealth start` |
| `aw-tauri exited` | Przyczyna jest w pliku `~/.cache/aw-stealth/log` |

## Gdzie co leży

| | Linux | macOS |
|---|---|---|
| Baza danych | `~/.local/share/activitywatch/aw-server-rust/sqlite.db` | `~/Library/Application Support/activitywatch/aw-server-rust/sqlite.db` |
| Ustawienia | `~/.config/activitywatch/aw-tauri/config.toml` | `~/Library/Application Support/activitywatch/aw-tauri/config.toml` |
| Logi programu | `~/.cache/activitywatch/aw-tauri/log/` | `~/Library/Logs/activitywatch/aw-tauri/` |

Dane zostają na Twoim komputerze.

## Aktualizacja i odinstalowanie

Automatyczne aktualizacje są wyłączone, bo podmieniłyby tę wersję na oficjalną. Żeby zaktualizować, wykonaj w katalogu `activitywatch`:

```sh
aw-stealth stop
git pull --recurse-submodules
```

Potem powtórz budowanie od polecenia `cargo build` w kroku 2.

Odinstalowanie na Linuksie: `aw-stealth stop`, `sudo apt remove aw-tauri`, `rm ~/.local/bin/aw-stealth`. Historia zostaje na dysku, dopóki nie usuniesz bazy danych.
