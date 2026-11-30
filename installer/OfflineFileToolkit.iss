#define AppName "Offline File Toolkit"
#define AppVersion "1.0.0"

[Setup]
AppId={{ED6A6B17-5918-4CB7-90D0-22AA4966B723}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Offline File Toolkit Contributors
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0.10240
WizardStyle=modern
SetupIconFile=..\assets\offline_file_toolkit.ico
UninstallDisplayIcon={app}\OfflineFileToolkit.exe
OutputDir=..\dist
OutputBaseFilename=Offline-File-Toolkit-Setup
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: checkedonce

[Files]
Source: "..\dist\Offline-File-Toolkit-Portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\OfflineFileToolkit.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\OfflineFileToolkit.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\OfflineFileToolkit.exe"; Description: "Launch Offline File Toolkit"; Flags: postinstall nowait skipifsilent
