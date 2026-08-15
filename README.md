# Lightening YT Downloader

A Windows desktop application developed by **Elyas Alshibani** for downloading content you are permitted to save.

## Updating

The app checks this repository's latest GitHub Release on launch. A release must attach both `LighteningYTDownloaderSetup.exe` and `update.json`. The application downloads the installer and runs it silently, so users do not need to uninstall or manually reinstall.

## Build

```powershell
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --onedir --noconsole --name "Lightening YT Downloader" --collect-all yt_dlp --collect-all imageio_ffmpeg app.py
iscc installer.iss
```
