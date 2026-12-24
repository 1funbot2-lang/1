import json
import tempfile
import unittest
from pathlib import Path

from core.settings import Settings


class SettingsTests(unittest.TestCase):
    def test_defaults_are_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            settings = Settings(path)
            self.assertTrue(path.exists())
            self.assertTrue(settings.game_dir.exists())
            self.assertEqual(settings.ram_mb, 4096)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            settings = Settings(path)
            settings.ram_mb = 8192
            settings.version = "1.21.4"
            settings.client_id = "public-client-id"
            settings.save()
            loaded = Settings(path)
            self.assertEqual(loaded.ram_mb, 8192)
            self.assertEqual(loaded.version, "1.21.4")
            self.assertEqual(loaded.client_id, "public-client-id")

    def test_ram_is_clamped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(json.dumps({"ram_mb": 50000}), encoding="utf-8")
            self.assertEqual(Settings(path).ram_mb, 12288)


if __name__ == "__main__":
    unittest.main()
