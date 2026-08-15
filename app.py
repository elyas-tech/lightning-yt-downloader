"""Lightening YT Downloader — developed by Elyas Alshibani."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request

import imageio_ffmpeg
import yt_dlp
from PySide6.QtCore import QObject, QSettings, QThread, QTimer, Signal, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QProgressBar, QVBoxLayout, QWidget)

APP_NAME = "Lightening YT Downloader"
APP_VERSION = "1.1.0"
DEVELOPER = "Elyas Alshibani | إلياس الشيباني"
MANIFEST_URL = "https://github.com/elyas-tech/lightning-yt-downloader/releases/latest/download/update.json"

TEXT = {
    "en": {"title": APP_NAME, "developer": "Developed by " + DEVELOPER,
           "url": "Video URL", "quality": "Quality", "folder": "Save folder", "browse": "Browse",
           "download": "Download", "cancel": "Cancel download", "ready": "Ready. Paste a YouTube link.",
           "busy": "Downloading. Cancel is available with Alt+C or Escape.", "cancelled": "Download cancelled.",
           "done": "Download complete.", "invalid": "Enter a valid YouTube link.", "error": "Error",
           "update": "Update available", "update_text": "Version {version} is available. Update now?", "later": "Later",
           "updating": "Downloading update…", "theme": "Dark theme", "language": "العربية"},
    "ar": {"title": "لايتنينغ لتحميل يوتيوب", "developer": "طوّره " + DEVELOPER,
           "url": "رابط الفيديو", "quality": "الجودة", "folder": "مجلد الحفظ", "browse": "استعراض",
           "download": "تحميل", "cancel": "إلغاء التنزيل", "ready": "جاهز. ألصق رابط يوتيوب.",
           "busy": "جارٍ التحميل. يتوفر الإلغاء عبر Alt+C أو Escape.", "cancelled": "تم إلغاء التنزيل.",
           "done": "اكتمل التنزيل.", "invalid": "أدخل رابط يوتيوب صحيحاً.", "error": "خطأ",
           "update": "يتوفر تحديث", "update_text": "يتوفر الإصدار {version}. هل تريد التحديث الآن؟", "later": "لاحقاً",
           "updating": "جارٍ تنزيل التحديث…", "theme": "المظهر الداكن", "language": "English"},
}

class Cancelled(Exception): pass

class DownloadWorker(QObject):
    progress = Signal(int); done = Signal(); cancelled = Signal(); failed = Signal(str)
    def __init__(self, url, folder, selector):
        super().__init__(); self.url, self.folder, self.selector = url, folder, selector; self.stop = threading.Event()
    def run(self):
        try:
            def hook(data):
                if self.stop.is_set(): raise Cancelled()
                if data.get("status") == "downloading":
                    total = data.get("total_bytes") or data.get("total_bytes_estimate")
                    if total: self.progress.emit(round(100 * data.get("downloaded_bytes", 0) / total))
            audio = self.selector == "audio"
            opts = {"format": "bestaudio/best" if audio else self.selector, "noplaylist": True,
                    "outtmpl": os.path.join(self.folder, "%(title)s.%(ext)s"), "progress_hooks": [hook],
                    "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe()}
            if audio: opts["postprocessors"] = [{"key":"FFmpegExtractAudio", "preferredcodec":"mp3", "preferredquality":"192"}]
            else: opts["merge_output_format"] = "mp4"
            with yt_dlp.YoutubeDL(opts) as ydl: ydl.download([self.url])
            self.done.emit()
        except Cancelled: self.cancelled.emit()
        except Exception as exc: self.failed.emit(str(exc))

class UpdateWorker(QObject):
    available = Signal(dict); failed = Signal()
    def run(self):
        try:
            with urllib.request.urlopen(MANIFEST_URL, timeout=6) as response:
                manifest = json.load(response)
            if version_key(manifest.get("version", "0")) > version_key(APP_VERSION) and manifest.get("installer_url"):
                self.available.emit(manifest)
            else: self.failed.emit()
        except Exception: self.failed.emit()

def version_key(value):
    return tuple(int(part) if part.isdigit() else 0 for part in value.split("."))

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.settings = QSettings("Elyas Alshibani", APP_NAME)
        self.lang = self.settings.value("language", "ar"); self.dark = self.settings.value("dark", False, type=bool)
        self.worker = self.thread = self.update_thread = None; self.formats = self.presets()
        self.setMinimumSize(650, 480); self.build(); self.refresh(); self.apply_theme()
        QShortcut(QKeySequence("Alt+C"), self, self.cancel); QShortcut(QKeySequence("Escape"), self, self.cancel)
        QTimer.singleShot(1800, self.check_updates)
    def t(self, key): return TEXT[self.lang][key]
    @staticmethod
    def presets():
        return {"720p MP4": "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]",
                "1080p MP4": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]", "MP3 (192 kbps)": "audio"}
    def build(self):
        root = QWidget(); self.setCentralWidget(root); box = QVBoxLayout(root); box.setContentsMargins(32, 28, 32, 28)
        self.heading = QLabel(); self.heading.setObjectName("heading"); box.addWidget(self.heading)
        self.credit = QLabel(); self.credit.setObjectName("credit"); box.addWidget(self.credit)
        top = QHBoxLayout(); top.addStretch(); self.theme = QPushButton(clicked=self.toggle_theme); self.language = QPushButton(clicked=self.switch_language); top.addWidget(self.theme); top.addWidget(self.language); box.addLayout(top)
        form = QFormLayout(); self.url = QLineEdit(); self.url.setAccessibleName("Video URL"); self.url_label = QLabel(); self.url_label.setBuddy(self.url); form.addRow(self.url_label, self.url)
        self.quality = QComboBox(); self.quality.addItems(self.formats.keys()); self.quality.setAccessibleName("Quality"); self.quality_label = QLabel(); self.quality_label.setBuddy(self.quality); form.addRow(self.quality_label, self.quality)
        row = QWidget(); r = QHBoxLayout(row); r.setContentsMargins(0,0,0,0); self.folder = QLineEdit(os.path.join(os.path.expanduser("~"), "Downloads")); self.browse = QPushButton(clicked=self.choose_folder); r.addWidget(self.folder); r.addWidget(self.browse); self.folder_label = QLabel(); self.folder_label.setBuddy(self.folder); form.addRow(self.folder_label, row); box.addLayout(form)
        actions = QHBoxLayout(); actions.addStretch(); self.download = QPushButton(clicked=self.start_download); self.cancel_button = QPushButton(clicked=self.cancel); self.cancel_button.setEnabled(False); self.cancel_button.setAccessibleName("Cancel download"); self.cancel_button.setAccessibleDescription("Stops the current download. Alt+C and Escape also cancel."); actions.addWidget(self.download); actions.addWidget(self.cancel_button); box.addLayout(actions)
        self.progress = QProgressBar(); self.progress.setAccessibleName("Download progress"); box.addWidget(self.progress); self.status = QLabel(); self.status.setWordWrap(True); self.status.setAccessibleName("Current status"); box.addWidget(self.status)
        self.setTabOrder(self.url, self.quality); self.setTabOrder(self.quality, self.folder); self.setTabOrder(self.folder, self.browse); self.setTabOrder(self.browse, self.download); self.setTabOrder(self.download, self.cancel_button); self.setTabOrder(self.cancel_button, self.theme)
    def refresh(self):
        self.setWindowTitle(self.t("title") + " " + APP_VERSION); self.heading.setText("⚡ " + self.t("title")); self.credit.setText(self.t("developer") + " • v" + APP_VERSION)
        self.url_label.setText(self.t("url")); self.quality_label.setText(self.t("quality")); self.folder_label.setText(self.t("folder")); self.browse.setText(self.t("browse")); self.download.setText(self.t("download")); self.cancel_button.setText(self.t("cancel")); self.theme.setText(self.t("theme")); self.language.setText(self.t("language")); self.set_status(self.t("ready"))
    def apply_theme(self):
        colors = ("#121722", "#f4f7fb", "#236ca3") if self.dark else ("#f4f7fb", "#162033", "#1769aa")
        self.setStyleSheet(f"QWidget{{background:{colors[0]};color:{colors[1]};font:10pt 'Segoe UI';}} QLineEdit,QComboBox{{padding:7px;background:#fff;color:#162033;}} QPushButton{{padding:8px 12px;background:{colors[2]};color:white;border-radius:4px;}} QPushButton:disabled{{background:#64748b;}} #heading{{font-size:22pt;font-weight:bold;color:#49a8f5;}} #credit{{color:#94a3b8;}}")
    def set_status(self, message): self.status.setText(message); self.status.setAccessibleDescription(message)
    def switch_language(self): self.lang = "en" if self.lang == "ar" else "ar"; self.settings.setValue("language", self.lang); self.refresh()
    def toggle_theme(self): self.dark = not self.dark; self.settings.setValue("dark", self.dark); self.apply_theme(); self.refresh()
    def choose_folder(self):
        value = QFileDialog.getExistingDirectory(self, self.t("browse"), self.folder.text())
        if value: self.folder.setText(value)
    def start_download(self):
        value = self.url.text().strip()
        if not value.startswith(("https://www.youtube.com/", "https://youtube.com/", "https://youtu.be/")):
            self.set_status(self.t("invalid")); QMessageBox.warning(self, self.t("error"), self.t("invalid")); return
        os.makedirs(self.folder.text(), exist_ok=True); self.progress.setValue(0); self.set_status(self.t("busy")); self.download.setEnabled(False)
        self.thread = QThread(self); self.worker = DownloadWorker(value, self.folder.text(), self.formats[self.quality.currentText()]); self.worker.moveToThread(self.thread); self.thread.started.connect(self.worker.run); self.worker.progress.connect(self.progress.setValue); self.worker.done.connect(self.finished); self.worker.cancelled.connect(self.was_cancelled); self.worker.failed.connect(self.failed)
        for signal in (self.worker.done, self.worker.cancelled, self.worker.failed): signal.connect(self.thread.quit)
        self.thread.finished.connect(self.worker.deleteLater); self.thread.start(); self.cancel_button.setEnabled(True); self.cancel_button.setFocus()
    def cancel(self):
        if self.worker and self.cancel_button.isEnabled(): self.worker.stop.set(); self.cancel_button.setEnabled(False); self.set_status(self.t("busy"))
    def reset_actions(self): self.download.setEnabled(True); self.cancel_button.setEnabled(False)
    def finished(self): self.reset_actions(); self.progress.setValue(100); self.set_status(self.t("done")); QMessageBox.information(self, APP_NAME, self.t("done"))
    def was_cancelled(self): self.reset_actions(); self.set_status(self.t("cancelled")); QMessageBox.information(self, APP_NAME, self.t("cancelled"))
    def failed(self, message): self.reset_actions(); self.set_status(self.t("error") + ": " + message); QMessageBox.critical(self, self.t("error"), message)
    def check_updates(self):
        self.update_thread = QThread(self); checker = UpdateWorker(); checker.moveToThread(self.update_thread); self.update_thread.started.connect(checker.run); checker.available.connect(self.offer_update); checker.available.connect(self.update_thread.quit); checker.failed.connect(self.update_thread.quit); self.update_thread.finished.connect(checker.deleteLater); self.update_thread.start()
    def offer_update(self, manifest):
        answer = QMessageBox.question(self, self.t("update"), self.t("update_text").format(version=manifest["version"]) + "\n\n" + manifest.get("notes", ""), QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if answer == QMessageBox.Yes: self.install_update(manifest)
    def install_update(self, manifest):
        try:
            self.set_status(self.t("updating")); path = os.path.join(tempfile.gettempdir(), "LighteningYTDownloaderSetup.exe")
            with urllib.request.urlopen(manifest["installer_url"], timeout=30) as response, open(path, "wb") as output: output.write(response.read())
            expected = manifest.get("sha256")
            if expected and hashlib.sha256(open(path, "rb").read()).hexdigest().lower() != expected.lower(): raise ValueError("Update integrity check failed")
            app = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0]); script = os.path.join(tempfile.gettempdir(), "lightening-update.cmd")
            with open(script, "w", encoding="utf-8") as out: out.write(f'@echo off\r\ntimeout /t 2 /nobreak >nul\r\n"{path}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART\r\nstart "" "{app}"\r\n')
            subprocess.Popen(["cmd", "/c", script], creationflags=subprocess.CREATE_NO_WINDOW); QApplication.quit()
        except Exception as error: self.failed(str(error))

if __name__ == "__main__":
    application = QApplication(sys.argv); window = Window(); window.show(); sys.exit(application.exec())
