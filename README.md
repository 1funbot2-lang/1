# KrisLauncher

Python desktop starter for Minecraft Java Edition using PySide6 and minecraft-launcher-lib.

## Features
- Dark desktop UI with Home, Versions and Settings screens.
- Fetches Minecraft version metadata and filters stable releases.
- Configurable game directory and RAM allocation.
- Background install/launch worker to keep the interface responsive.
- JSON settings persistence.

## Run
Requires Python 3.10+ and a compatible Java runtime.

Windows: run `run.bat`.
macOS/Linux: run `./run.sh`.

Manual setup:
```bash
python -m venv .venv
# activate the environment, then:
pip install -r requirements.txt
python main.py
```

## Authentication status
This is a starter foundation. Microsoft OAuth, secure OS-keychain token storage and game-ownership verification still need to be implemented before this can be considered a complete authenticated launcher. Do not treat the placeholder local profile as premium authentication.

## Structure
- `main.py` — PySide6 application and screens
- `core/launcher.py` — Minecraft install/launch adapter
- `core/settings.py` — JSON settings
- `requirements.txt` — Python dependencies

See the bundled README for architecture notes and production milestones.

License: MIT for this starter. `minecraft-launcher-lib` retains its BSD-2-Clause license.
