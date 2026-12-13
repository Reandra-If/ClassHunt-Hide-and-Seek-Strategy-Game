# AGENTS.md

Hide-and-seek game with player matching (Python OOP project, CustomTkinter + pandas, no server: opponents are bots loaded from `data/pemain.json`).
UI text, log messages, docstrings, test names and `rekap.md` are in Indonesian; keep new user-facing strings and log lines Indonesian.

## Commands

- Run with **Windows Python**, not WSL's `python3` (it has no `pandas`, `customtkinter` or `tkinter`). From a WSL shell use `py.exe <args>`; from PowerShell/CMD use `py <args>`. Verified setup: Python 3.13.5, pandas 3.0.2, customtkinter 6.0.0.
- Run everything from the repo root.
- Install: `py -m pip install -r requirements.txt`
- Console simulation: `py main.py`. GUI: `py run_gui.py`.
- Seed data: `py data_awal.py` generates missing players, match history and skill log in `data/`; add `--reset` to force regeneration.
- Tests: `py -m unittest discover -s tests -v`. This is the only automated check: no linter, formatter, type-checker or CI is configured.
- One test: `py -m unittest tests.test_bagian1.TestRoomRules.test_silver_dan_platinum_ditolak`, or `py -m unittest discover -s tests -k <pattern>`.
- `TestGUI` opens real Tk windows; it is skipped automatically when no display is available.

## `data/` is tracked state

- `main.py` and a completed GUI match rewrite tracked files: `pemain.json` (rank points, role history, rewards, session, inventory), `riwayat_match.csv`, `log_skill.txt`, `log_role.txt`. Diffs there after running the app are expected.
- Tests must never write to the real `data/`. Any test that touches files subclasses `DataSementara` (tests/test_bagian1.py), which points the path constants of `services/storage.py` at a temp dir. A new path constant in `storage.py` must be added to the tuple in `DataSementara.setUp`, or tests will write to the real `data/`.
- `py data_awal.py --reset` regenerates `pemain.json` (12 players, role history cleared), `riwayat_match.csv` and `log_skill.txt`; it leaves `log_role.txt` untouched.
- GUI purchases and upgrades also save `pemain.json`. Match history has `session_id` and `map_index`, which are both 0 for CLI and seed rows. Older player JSON and history CSV remain readable.
- `data/skills.csv` is read only by `main.py` (`load_skills_csv`); GUI matches use the hard-coded skill values in `models/skills.py` and `models/entities.py`. `data/skill karakter.csv` is documentation only; no code reads it.

## Git

- Working-tree files are a mix of CRLF and LF while the index is all LF, and there is no `.gitattributes`. WSL Git therefore lists source files as modified when only their line endings differ; Windows Git (`git.exe`, `core.autocrlf=true`) does not. Use `git diff --ignore-cr-at-eol` or `git.exe` to see real changes, and never stage a file whose diff disappears with `--ignore-cr-at-eol`.
- `__pycache__/*.cpython-312.pyc` files are tracked and there is no `.gitignore`, so `git add -A` picks up new `.pyc` files. Never stage `__pycache__`.

## Architecture

- `models/`: domain logic only. `matching_models.py` is the lobby side (`RankSystem`, `RoomPlayer`, `Room`); `entities.py` holds the in-match characters and keyboard-controlled variants. `map_models.py` defines the ASCII layouts and BFS, `session_models.py` defines rotation and progress, `reward_models.py` counts rewards, and `item_models.py` defines the active items.
- `services/`: `game_match.py` (`Match`: `step()` advances one tick, `run()` plays to the end), `matchmaker.py` (backtracking over whole rooms), `role_picker.py`, `session_manager.py` (session progress and result processing shared by GUI and CLI), `toko.py` (item purchases and upgrades), `audio.py` (background music; `PengelolaMusik` picks pygame, then winsound, then silence), and `storage.py` (file I/O through module-level path constants).
- `RoomPlayer` and `Survivor`/`Hunter` are unrelated classes. `Match` creates new characters at map spawns and accepts an optional controlled nickname and inventory; results are joined back to players by exact nickname comparison (`p.nickname == match.hunter.name`).
- `gui/app.py`: `App` owns all state and logic (`handle_*` methods). Pages in `gui/*_page.py` are built once, toggled with `grid()`/`grid_remove()`, refreshed in `on_show()`, and receive only callbacks and getters; they import `models` but never `services`. Warna widget berasal dari tema kustom `gui/tema_classhunt.json` (dimuat lewat `set_default_color_theme`); `gui/tema.py` menyimpan token mentah (warna canvas, `warna_tier`, `warna_aksen`) dan `pastikan_familia` yang mengganti family font tema ke font yang benar-benar terpasang sebelum widget dibuat.
- `handle_login` hanya memvalidasi dan menyiapkan state; halaman login yang memicu perpindahan: animasi partikel meledak saat sukses, overlay selamat datang diputar, lalu halaman memanggil callback `on_enter_lobby` yang menjalankan `show_frame("lobby")`.
- The GUI advances a match with `match.step()` on a 1000 ms `after()` timer on the main thread. Each map has a 600-tick limit. Matchmaking and the hunter draw repeat for each of the three maps in a session.

## Easy to break

- Log lines are parsed back by `services/storage.py`: skill lines are selected by the `[SKILL]` marker, the player name is read as the first word after the second `"] "` (format `[{time:03d}s] [SKILL] <name> ...`), and `_deteksi_jenis_skill` recognizes skills from keywords in the Indonesian messages written in `models/skills.py` (`menyembuhkan`, `menyenter`, `mengaktifkan Dash`, `meng-stun survivor`, `menjadi transparan`). Changing that format or wording silently corrupts skill statistics. Item usage is saved with the `[ITEM]` marker.
- Rules enforced by tests: a match is exactly 6 players (1 hunter, 5 survivors); a room, and the players combined into a match, span at most 1 tier; a room is never split; a `must_include` room is always part of the result; a player is excluded from the hunter draw after `MAX_HUNTER` (3) hunter roles in the last `HUNTER_WINDOW` (10) matches (if all are excluded, the player with the fewest hunter roles is picked).
- `rekap.md` documents the rules, design decisions, fixed bugs and open team notes.
