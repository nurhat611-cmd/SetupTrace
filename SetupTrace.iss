#define AppName "SetupTrace"
#define AppVersion "0.1.0"
#define AppExe "SetupTrace.exe"
#ifndef AppDist
  #define AppDist "build\dist\SetupTrace"
#endif

[Setup]
AppId={{FC3227E8-0C75-4DC9-9197-A1EA52A2E2DB}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=SetupTrace contributors
VersionInfoVersion=0.1.0.0
DefaultDirName={localappdata}\Programs\SetupTrace
DefaultGroupName=SetupTrace
UninstallDisplayIcon={app}\{#AppExe}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0
DisableProgramGroupPage=yes
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputBaseFilename=SetupTrace-Setup-x64
OutputDir=build\release
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#AppDist}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "example-procmon.csv"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\SetupTrace"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\SetupTrace"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,SetupTrace}"; Flags: nowait postinstall skipifsilent; WorkingDir: "{app}"
