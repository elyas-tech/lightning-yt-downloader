#define AppName "Lightening YT Downloader"
#define AppVersion "1.1.0"
#define AppExeName "Lightening YT Downloader.exe"

[Setup]
AppId={{3F8B5742-B35D-4511-A36E-1F2C172B84E7}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Elyas Alshibani
DefaultDirName={localappdata}\Programs\{#AppName}
OutputDir=release
OutputBaseFilename=LighteningYTDownloaderSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible

[Files]
Source: "dist\Lightening YT Downloader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
