"""Microsoft OAuth/PKCE for Minecraft accounts; refresh tokens stay in OS key storage."""
from __future__ import annotations

import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from typing import Callable

import keyring
import minecraft_launcher_lib
from minecraft_launcher_lib.exceptions import InvalidRefreshToken

SERVICE = "KrisLauncher"
TOKEN_KEY = "minecraft_refresh_token"


class AuthenticationError(RuntimeError):
    pass


class MicrosoftAuthService:
    def __init__(self, client_id: str, redirect_uri: str):
        self.client_id = client_id.strip()
        self.redirect_uri = redirect_uri.strip()
        self.session: dict | None = None

    def _validate(self):
        if not self.client_id:
            raise AuthenticationError("Укажи Microsoft Application Client ID в настройках.")
        parsed = urlsplit(self.redirect_uri)
        if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1"} or not parsed.port:
            raise AuthenticationError("Redirect URI должен выглядеть как http://localhost:8765/callback.")

    @staticmethod
    def _save_token(token: str):
        try:
            if getattr(keyring.get_keyring(), "priority", 0) <= 0:
                raise AuthenticationError("Нет защищённого системного хранилища паролей. Настрой Keychain, Credential Manager или Secret Service.")
            keyring.set_password(SERVICE, TOKEN_KEY, token)
        except AuthenticationError:
            raise
        except Exception as exc:
            raise AuthenticationError("Не удалось сохранить токен в защищённом системном хранилище.") from exc

    def sign_in(self, open_browser: Callable[[str], None], report: Callable[[int, str], None] | None = None) -> dict:
        self._validate()
        parsed = urlsplit(self.redirect_uri)
        callback_path = parsed.path or "/"
        result: dict[str, str] = {}
        login_url, state, verifier = minecraft_launcher_lib.microsoft_account.get_secure_login_data(
            self.client_id, self.redirect_uri
        )

        class Handler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if urlsplit(handler.path).path != callback_path:
                    handler.send_error(404)
                    return
                callback_url = f"{parsed.scheme}://{parsed.netloc}{handler.path}"
                try:
                    result["code"] = minecraft_launcher_lib.microsoft_account.parse_auth_code_url(callback_url, state)
                    body = b"<html><body><h2>KrisLauncher: login complete</h2><p>Return to the app.</p></body></html>"
                    handler.send_response(200)
                except Exception as exc:
                    result["error"] = str(exc)
                    body = b"<html><body>Login failed. Return to KrisLauncher.</body></html>"
                    handler.send_response(400)
                handler.send_header("Content-Type", "text/html; charset=utf-8")
                handler.send_header("Content-Length", str(len(body)))
                handler.send_header("Cache-Control", "no-store")
                handler.end_headers()
                handler.wfile.write(body)

            def log_message(self, _format, *_args):
                return

        try:
            server = HTTPServer(("127.0.0.1", parsed.port), Handler)
        except OSError as exc:
            raise AuthenticationError(f"Не удалось открыть локальный порт {parsed.port}.") from exc
        server.timeout = 1
        try:
            if report:
                report(1, "Ожидание входа в Microsoft в браузере…")
            open_browser(login_url)
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline and "code" not in result and "error" not in result:
                server.handle_request()
            if "error" in result:
                raise AuthenticationError(f"Ошибка ответа Microsoft: {result['error']}")
            if "code" not in result:
                raise AuthenticationError("Время ожидания входа истекло. Повтори попытку.")
            if report:
                report(70, "Проверка профиля и лицензии Minecraft…")
            account = minecraft_launcher_lib.microsoft_account.complete_login(
                self.client_id, None, self.redirect_uri, result["code"], verifier
            )
            # complete_login checks that this Microsoft account owns Minecraft Java Edition.
            self._save_token(account["refresh_token"])
            self.session = account
            if report:
                report(100, f"Вход выполнен: {account['name']}")
            return account
        finally:
            server.server_close()

    def restore(self) -> dict | None:
        self._validate()
        try:
            token = keyring.get_password(SERVICE, TOKEN_KEY)
        except Exception as exc:
            raise AuthenticationError("Системное хранилище учётных данных недоступно.") from exc
        if not token:
            self.session = None
            return None
        try:
            account = minecraft_launcher_lib.microsoft_account.complete_refresh(
                self.client_id, None, None, token
            )
            self._save_token(account["refresh_token"])
            self.session = account
            return account
        except InvalidRefreshToken:
            self.session = None
            try:
                keyring.delete_password(SERVICE, TOKEN_KEY)
            except Exception:
                pass
            return None
        except Exception as exc:
            # Keep the refresh token on transient network/API failures.
            raise AuthenticationError(
                "Не удалось обновить Microsoft-сессию. Проверь подключение к интернету и повтори попытку."
            ) from exc

    def sign_out(self):
        try:
            keyring.delete_password(SERVICE, TOKEN_KEY)
        except Exception:
            pass
        self.session = None
