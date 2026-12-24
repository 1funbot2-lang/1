from __future__ import annotations

from pathlib import Path
from typing import Callable
import shutil
import subprocess

import minecraft_launcher_lib

Progress = Callable[[int, str], None]


class LauncherError(RuntimeError):
    """Raised for actionable launcher errors."""


class MinecraftService:
    """Adapter around minecraft-launcher-lib's metadata/install APIs."""

    def __init__(self, game_dir: Path):
        self.game_dir = Path(game_dir).expanduser()
        self.game_dir.mkdir(parents=True, exist_ok=True)

    def list_versions(self) -> list[dict]:
        try:
            return minecraft_launcher_lib.utils.get_version_list()
        except Exception as exc:
            raise LauncherError(f"Не удалось получить список версий: {exc}") from exc

    def install_and_launch(self, version: str, ram_mb: int, account: dict, report: Progress):
        if not version:
            raise LauncherError("Не выбрана версия Minecraft.")
        if not account or not all(account.get(key) for key in ("name", "id", "access_token")):
            raise LauncherError("Сначала подключи Microsoft-аккаунт с Minecraft Java Edition.")
        java = shutil.which("java")
        if not java:
            raise LauncherError(
                "Java не найдена. Установи Java, совместимую с выбранной версией Minecraft, "
                "добавь java в PATH и перезапусти KrisLauncher."
            )

        current_max = {"value": 0}

        def set_status(status: str):
            report(2, str(status))

        def set_max(maximum: int):
            current_max["value"] = max(0, int(maximum))

        def set_progress(value: int):
            maximum = current_max["value"]
            percent = int(5 + 85 * int(value) / maximum) if maximum else 5
            report(min(92, percent), f"Загрузка файлов Minecraft… {value}/{maximum}" if maximum else "Загрузка файлов Minecraft…")

        try:
            report(2, f"Проверка и установка Minecraft {version}…")
            callback = {"setStatus": set_status, "setProgress": set_progress, "setMax": set_max}
            minecraft_launcher_lib.install.install_minecraft_version(
                version, str(self.game_dir), callback=callback
            )
            report(95, "Подготовка игрового процесса…")
            options = {
                "username": account["name"],
                "uuid": account["id"],
                "token": account["access_token"],
                "executablePath": java,
                "defaultExecutablePath": java,
                "jvmArguments": [f"-Xmx{int(ram_mb)}M", "-Xms1G"],
                "launcherName": "KrisLauncher",
                "launcherVersion": "0.1.0",
            }
            command = minecraft_launcher_lib.command.get_minecraft_command(
                version, str(self.game_dir), options
            )
            subprocess.Popen(command, cwd=str(self.game_dir), close_fds=True)
            return f"Minecraft {version} запущен для {account['name']}."
        except LauncherError:
            raise
        except Exception as exc:
            raise LauncherError(f"Ошибка установки или запуска Minecraft: {exc}") from exc
