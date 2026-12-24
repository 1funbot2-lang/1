from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    config_path: Path
    game_dir: Path = Path.home() / ".krislauncher" / "minecraft"
    ram_mb: int = 4096
    version: str = ""
    client_id: str = ""
    redirect_uri: str = "http://localhost:8765/callback"

    def __post_init__(self):
        self.config_path = Path(self.config_path)
        self.load()

    def load(self):
        if not self.config_path.exists():
            self.game_dir.mkdir(parents=True, exist_ok=True)
            self.save()
            return
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            self.game_dir = Path(data.get("game_dir", str(self.game_dir))).expanduser()
            self.ram_mb = max(1024, min(12288, int(data.get("ram_mb", self.ram_mb))))
            self.version = str(data.get("version", self.version))
            self.client_id = str(data.get("client_id", self.client_id)).strip()
            self.redirect_uri = str(data.get("redirect_uri", self.redirect_uri)).strip()
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
        self.game_dir.mkdir(parents=True, exist_ok=True)

    def save(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "game_dir": str(self.game_dir),
            "ram_mb": self.ram_mb,
            "version": self.version,
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
        }
        self.config_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
