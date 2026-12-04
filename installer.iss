; Inno Setup installer for Sound Toolkit
#define AppName "Sound Toolkit"
#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif
#define AppPublisher "Sound Toolkit"
#define AppExeName "SoundToolkit.exe"

[Setup]
AppId={{8F9D7A31-6E2B-4A71-9F2C-0E8A6B4D2C11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\Sound Toolkit
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=SoundToolkit-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
LicenseFile=LICENSE
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\SoundToolkit.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Sound Toolkit"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\Sound Toolkit"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
