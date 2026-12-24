# KrisLauncher

A modern Python desktop foundation for Minecraft Java Edition, built with PySide6 and `minecraft-launcher-lib`.

## Included

- Dark desktop UI with Home, Versions and Settings screens.
- Minecraft version catalog and stable-release filter.
- Background installation/repair and launch worker with progress reporting.
- Configurable game directory and RAM allocation.
- Microsoft OAuth authorization-code flow with PKCE and a loopback callback.
- Minecraft profile / entitlement validation through `minecraft-launcher-lib`.
- Refresh-token storage through the operating system credential backend via `keyring`; no refresh tokens in `config.json`.
- Unit tests for settings persistence and a GitHub Actions CI workflow.

## Requirements

- Python 3.10+.
- Java available on PATH and compatible with the selected Minecraft version.
- Microsoft account with Minecraft: Java Edition entitlement.
- Microsoft application Client ID with permission to use Minecraft API.
- OS credential storage available to Python `keyring` (Windows Credential Manager, macOS Keychain, or a supported Linux Secret Service backend).

## Run

**Windows:** run `run.bat`.

**macOS / Linux:** run `./run.sh`.

Manual setup:

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Microsoft OAuth setup

1. Register a Microsoft/Azure application that is permitted to use the Minecraft API.
2. Add `http://localhost:8765/callback` as a redirect URI in the application configuration.
3. Copy the Application (client) ID into **Settings → Microsoft OAuth → Application Client ID**.
4. Save settings, return to Home, and press **Войти через Microsoft**.
5. Finish sign-in in the browser. The library's `complete_login` validates the Minecraft profile and ownership entitlement. Microsoft notes that newly created Azure apps may need permission approval before Minecraft API calls work.

The Client ID is a public identifier, not a password. Do not put an application client secret or access/refresh tokens in `config.json`. This starter uses PKCE and stores only the refresh token in the OS credential store. If no secure OS credential backend is available, token persistence fails closed.

## Project structure

```text
krislauncher/
├── main.py
├── core/
│   ├── auth.py
│   ├── launcher.py
│   └── settings.py
├── tests/
│   └── test_settings.py
├── .github/workflows/ci.yml
├── requirements.txt
├── run.bat
└── run.sh
```

## Production milestones

Automatic Java runtime management per game version, Forge/Fabric/Quilt profile management, crash-log viewer, cancel/retry download controls, stronger integration tests, packaged builds, code signing, updater channel and localization polish.

## References

- [minecraft-launcher-lib 8.0 documentation](https://minecraft-launcher-lib.readthedocs.io/en/stable/)
- [Microsoft Login tutorial](https://minecraft-launcher-lib.readthedocs.io/en/stable/tutorial/microsoft_login.html)
- [Install API](https://minecraft-launcher-lib.readthedocs.io/en/stable/modules/install.html)
- [Command API](https://minecraft-launcher-lib.readthedocs.io/en/stable/modules/command.html)

## License

MIT for KrisLauncher starter code. Dependencies retain their respective upstream licenses.
