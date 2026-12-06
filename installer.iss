#define MyAppName "TruckParts Manager"
#define MyAppVersion "1.0.0"
#define MyAppExeName "TruckPartsManager.exe"

[Setup]
AppId={{A7B3D8F1-6C42-4E95-9A21-8F0D5C7B3142}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=TruckParts Manager
DefaultDirName={autopf}\TruckPartsManager
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=app\assets\logo.ico
OutputDir=release
OutputBaseFilename=TruckPartsManager-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
Uninstallable=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Дополнительные задачи:"; Flags: unchecked

[Files]
Source: "dist\TruckPartsManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\TruckParts Manager"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\TruckParts Manager"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить TruckParts Manager"; Flags: postinstall nowait skipifsilent