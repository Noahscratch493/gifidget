
#define MyAppName "Gifidget"
#define MyAppVersion "1.0.0"

[Setup]
AppId={{A8D4E2B1-91C7-4D52-A6F0-72B8C3E91F20}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Gifidget
DefaultGroupName=Gifidget
OutputDir=installer
OutputBaseFilename=GifidgetSetup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Gifidget.exe

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\Gifidget\*"; DestDir: "{app}"; \
    Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Gifidget"; Filename: "{app}\Gifidget.exe"
Name: "{autodesktop}\Gifidget"; \
    Filename: "{app}\Gifidget.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Gifidget.exe"; \
    Description: "Launch Gifidget"; \
    Flags: postinstall nowait skipifsilent
