"""KrisLauncher desktop application."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPushButton, QProgressBar,
    QSlider, QStackedWidget, QVBoxLayout, QWidget,
)

from core.auth import MicrosoftAuthService
from core.launcher import MinecraftService, LauncherError
from core.settings import Settings

ROOT = Path(__file__).resolve().parent
VERSION = "0.1.0"
STYLE = """
QMainWindow,QWidget#root{background:#0b0e14;color:#ecf1f8}
QWidget{color:#ecf1f8;font-family:'Segoe UI';font-size:13px}
QFrame#sidebar{background:#101520;border-right:1px solid #202a39}
QFrame#panel{background:#121a27;border:1px solid #253247;border-radius:16px}
QLabel#brand{font-size:23px;font-weight:800;letter-spacing:1px}
QLabel#muted{color:#8998ad} QLabel#heading{font-size:27px;font-weight:750}
QPushButton{background:#1b2636;border:1px solid #2a3a50;border-radius:10px;padding:11px 16px}
QPushButton:hover{background:#26364c}
QPushButton#primary{background:#65d68a;color:#08130c;border:0;font-weight:800;padding:14px 22px}
QPushButton#nav{background:transparent;border:0;color:#9eacc0;text-align:left}
QPushButton#nav:checked{background:#1b2b3d;color:#79dfa0}
QLineEdit,QComboBox{background:#0d1420;border:1px solid #2a3a50;border-radius:9px;padding:10px}
QProgressBar{background:#0b111b;border:0;border-radius:5px;height:9px}
QProgressBar::chunk{background:#6ddd94;border-radius:5px}
"""


class Worker(QThread):
    progress = Signal(int, str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn(lambda n, text: self.progress.emit(n, text)))
        except Exception as exc:
            self.failed.emit(str(exc))


class AuthWorker(QThread):
    progress = Signal(int, str)
    open_url = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, auth, restore=False):
        super().__init__()
        self.auth, self.restore = auth, restore

    def run(self):
        try:
            account = self.auth.restore() if self.restore else self.auth.sign_in(
                self.open_url.emit, lambda p, t: self.progress.emit(p, t)
            )
            self.done.emit(account)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("KrisLauncher")
        self.setMinimumSize(980, 650)
        self.settings = Settings(ROOT / "config.json")
        self.game = MinecraftService(self.settings.game_dir)
        self.auth = MicrosoftAuthService(self.settings.client_id, self.settings.redirect_uri)
        self.worker = self.auth_worker = None
        self.account = None
        self.build_ui()
        self.refresh_versions()
        if self.settings.client_id:
            self.start_auth(restore=True)

    def panel(self, title, description=""):
        frame = QFrame(objectName="panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 18, 20, 18)
        label = QLabel(title)
        label.setStyleSheet("font-size:16px;font-weight:700")
        layout.addWidget(label)
        if description:
            text = QLabel(description)
            text.setWordWrap(True)
            text.setObjectName("muted")
            layout.addWidget(text)
        return frame, layout

    def build_ui(self):
        root = QWidget(objectName="root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        side = QFrame(objectName="sidebar")
        side.setFixedWidth(220)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(20, 28, 20, 20)
        sv.addWidget(QLabel("KRISLAUNCHER", objectName="brand"))
        sv.addWidget(QLabel("MINECRAFT JAVA EDITION", objectName="muted"))
        sv.addSpacing(25)
        self.pages = QStackedWidget()
        self.nav = []
        for title, builder in [("⌂   Главная", self.home), ("▦   Версии", self.versions_page), ("⚙   Настройки", self.settings_page)]:
            button = QPushButton(title, objectName="nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=len(self.nav): self.navigate(i))
            self.nav.append(button)
            sv.addWidget(button)
            self.pages.addWidget(builder())
        sv.addStretch()
        sv.addWidget(QLabel(f"KrisLauncher • {VERSION}", objectName="muted"))
        outer.addWidget(side)
        content = QVBoxLayout()
        content.setContentsMargins(28, 24, 28, 24)
        content.addWidget(self.pages)
        outer.addLayout(content, 1)
        self.setCentralWidget(root)
        self.setStyleSheet(STYLE)
        self.navigate(0)

    def home(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        head = QHBoxLayout()
        head.addWidget(QLabel("Добро пожаловать в KrisLauncher", objectName="heading"))
        head.addStretch()
        self.account_label = QLabel("Аккаунт: не подключён", objectName="muted")
        head.addWidget(self.account_label)
        self.login = QPushButton("Войти через Microsoft")
        self.login.clicked.connect(self.toggle_account)
        head.addWidget(self.login)
        layout.addLayout(head)

        hero, hv = self.panel("ТВОЙ МИР. ТВОИ ПРАВИЛА.", "Версии, память, папка игры и запуск Minecraft Java в одном месте.")
        hv.addSpacing(20)
        row = QHBoxLayout()
        row.addWidget(QLabel("Версия игры"))
        self.version = QComboBox()
        self.version.setMinimumWidth(220)
        self.version.currentTextChanged.connect(lambda value: setattr(self.settings, "version", value))
        row.addWidget(self.version)
        row.addStretch()
        self.play = QPushButton("▶   ИГРАТЬ", objectName="primary")
        self.play.clicked.connect(self.launch_game)
        row.addWidget(self.play)
        hv.addLayout(row)
        layout.addWidget(hero)

        cards = QHBoxLayout()
        for title, description in [
            ("Быстрый старт", "Выбери версию и нажми «Играть»."),
            ("Настройки", "Управляй памятью и расположением файлов."),
            ("Безопасность", "Вход Microsoft и проверка права владения игрой."),
        ]:
            card, _ = self.panel(title, description)
            cards.addWidget(card)
        layout.addLayout(cards)

        status, sl = self.panel("Состояние лаунчера")
        self.status = QLabel("Загружаем список версий…", objectName="muted")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        sl.addWidget(self.status)
        sl.addWidget(self.progress)
        layout.addWidget(status)
        layout.addStretch()
        return page

    def versions_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Менеджер версий", objectName="heading"))
        box, bl = self.panel("Доступные релизы", "Список загружается из официального каталога Minecraft.")
        self.filter = QComboBox()
        self.filter.addItems(["Стабильные релизы", "Все версии"])
        self.filter.currentIndexChanged.connect(self.refresh_versions)
        refresh = QPushButton("Обновить список")
        refresh.clicked.connect(self.refresh_versions)
        self.version_list = QLabel("Загрузка…", objectName="muted")
        self.version_list.setWordWrap(True)
        bl.addWidget(self.filter)
        bl.addWidget(refresh)
        bl.addWidget(self.version_list)
        layout.addWidget(box)
        layout.addStretch()
        return page

    def settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("Настройки", objectName="heading"))
        ram_box, rl = self.panel("Память Java", "Максимальное количество памяти, доступное игре.")
        self.ram_label = QLabel(f"{self.settings.ram_mb} MB")
        self.ram = QSlider(Qt.Horizontal)
        self.ram.setRange(1024, 12288)
        self.ram.setSingleStep(512)
        self.ram.setValue(self.settings.ram_mb)
        self.ram.valueChanged.connect(lambda n: self.ram_label.setText(f"{n} MB"))
        rl.addWidget(self.ram_label)
        rl.addWidget(self.ram)
        folder, fl = self.panel("Папка Minecraft", str(self.settings.game_dir))
        pick = QPushButton("Выбрать папку…")
        pick.clicked.connect(self.choose_folder)
        fl.addWidget(pick)
        self.folder_label = QLabel(str(self.settings.game_dir), objectName="muted")
        self.folder_label.setWordWrap(True)
        fl.addWidget(self.folder_label)
        oauth, ol = self.panel("Microsoft OAuth", "Укажи Client ID зарегистрированного приложения с разрешением на Minecraft API. Redirect URI должен быть добавлен в настройках этого приложения.")
        self.client_id = QLineEdit(self.settings.client_id)
        self.client_id.setPlaceholderText("Application (client) ID")
        self.redirect = QLineEdit(self.settings.redirect_uri)
        self.redirect.setPlaceholderText("http://localhost:8765/callback")
        ol.addWidget(QLabel("Application Client ID"))
        ol.addWidget(self.client_id)
        ol.addWidget(QLabel("Redirect URI"))
        ol.addWidget(self.redirect)
        save = QPushButton("Сохранить настройки", objectName="primary")
        save.clicked.connect(self.save_settings)
        layout.addWidget(ram_box)
        layout.addWidget(folder)
        layout.addWidget(oauth)
        layout.addWidget(save)
        layout.addStretch()
        return page

    def navigate(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav):
            button.setChecked(i == index)

    def refresh_versions(self):
        try:
            items = self.game.list_versions()
            current = self.version.currentText() or self.settings.version
            all_versions = self.filter.currentIndex() == 1
            shown = items if all_versions else [v for v in items if v.get("type") == "release"]
            self.version.blockSignals(True)
            self.version.clear()
            self.version.addItems([v["id"] for v in shown])
            index = self.version.findText(current)
            if index >= 0:
                self.version.setCurrentIndex(index)
            self.version.blockSignals(False)
            releases = [v["id"] for v in items if v.get("type") == "release"]
            self.version_list.setText("Последние релизы: " + ", ".join(releases[:20]))
            self.status.setText(f"Найдено версий: {len(items)}")
        except Exception as exc:
            self.version_list.setText(f"Не удалось загрузить версии: {exc}")
            self.status.setText("Не удалось обновить каталог версий.")

    def choose_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, "Папка Minecraft", str(self.settings.game_dir))
        if chosen:
            self.settings.game_dir = Path(chosen)
            self.game = MinecraftService(self.settings.game_dir)
            self.folder_label.setText(chosen)

    def save_settings(self):
        self.settings.ram_mb = self.ram.value()
        self.settings.version = self.version.currentText()
        self.settings.client_id = self.client_id.text().strip()
        self.settings.redirect_uri = self.redirect.text().strip()
        self.settings.save()
        self.auth = MicrosoftAuthService(self.settings.client_id, self.settings.redirect_uri)
        self.status.setText("Настройки сохранены.")
        QMessageBox.information(self, "KrisLauncher", "Настройки сохранены.")

    def toggle_account(self):
        if self.account:
            if QMessageBox.question(self, "Выход", "Отключить Microsoft-аккаунт?") == QMessageBox.StandardButton.Yes:
                self.auth.sign_out()
                self.set_account(None)
            return
        if not self.settings.client_id:
            QMessageBox.information(self, "Нужна настройка", "Укажи Application Client ID в разделе «Настройки».")
            self.navigate(2)
            return
        self.start_auth()

    def start_auth(self, restore=False):
        if self.auth_worker and self.auth_worker.isRunning():
            return
        self.login.setEnabled(False)
        self.auth_worker = AuthWorker(self.auth, restore)
        self.auth_worker.open_url.connect(lambda url: QDesktopServices.openUrl(QUrl(url)))
        self.auth_worker.progress.connect(self.on_progress)
        self.auth_worker.done.connect(self.on_auth_done)
        self.auth_worker.failed.connect(self.on_auth_failed)
        self.auth_worker.start()

    def set_account(self, account):
        self.account = account
        self.account_label.setText(f"Аккаунт: {account['name']}" if account else "Аккаунт: не подключён")
        self.login.setText("Выйти" if account else "Войти через Microsoft")
        self.login.setEnabled(True)

    def on_auth_done(self, account):
        self.set_account(account)
        self.status.setText(f"Microsoft-аккаунт подключён: {account['name']}" if account else "Войди через Microsoft для запуска.")

    def on_auth_failed(self, error):
        self.login.setEnabled(True)
        self.status.setText("Не удалось подключить аккаунт.")
        QMessageBox.warning(self, "Ошибка входа", error)

    def launch_game(self):
        version = self.version.currentText()
        if not version:
            QMessageBox.warning(self, "Нет версии", "Сначала выбери версию Minecraft.")
            return
        if not self.settings.client_id:
            QMessageBox.information(self, "Нужна настройка", "Настрой Microsoft OAuth в разделе «Настройки».")
            self.navigate(2)
            return
        self.settings.ram_mb = self.ram.value()
        self.settings.version = version
        self.settings.save()

        def run(report):
            account = self.auth.restore()
            if not account:
                raise LauncherError("Сессия Microsoft не найдена. Нажми «Войти через Microsoft».")
            return self.game.install_and_launch(version, self.settings.ram_mb, account, report)

        self.run_task(run, "Проверка Microsoft-аккаунта…")

    def run_task(self, fn, initial):
        if self.worker and self.worker.isRunning():
            return
        self.play.setEnabled(False)
        self.progress.setValue(0)
        self.status.setText(initial)
        self.worker = Worker(fn)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def on_progress(self, value, message):
        self.progress.setValue(max(0, min(100, value)))
        self.status.setText(message)

    def on_done(self, result):
        self.play.setEnabled(True)
        self.progress.setValue(100)
        self.status.setText(str(result or "Готово."))

    def on_failed(self, error):
        self.play.setEnabled(True)
        self.status.setText("Не удалось выполнить операцию.")
        QMessageBox.critical(self, "Ошибка KrisLauncher", error)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("KrisLauncher")
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
