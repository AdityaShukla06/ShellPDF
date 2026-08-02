; Inno Setup Script for ShellPDF
; Production Windows Installer Configuration

#define MyAppName "ShellPDF"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "ShellPDF Engineering Team"
#define MyAppURL "https://github.com/ShellPDF/ShellPDF"
#define MyAppExeName "ShellPDF.exe"

[Setup]
AppId={{7F9C6E21-A32B-4C9D-B12E-8E8F8C8A9B2C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\output
OutputBaseFilename=ShellPDF-Setup-v1.0.0
SetupIconFile=..\icons\app.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\icons\app.ico
UninstallDisplayName={#MyAppName} v{#MyAppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "contextmenu"; Description: "Add 'Convert to PDF with ShellPDF' to Windows Explorer right-click context menu"; GroupDescription: "Windows Integration:"

[Files]
; Main Executable & PyInstaller Dist Payload
Source: "..\dist\ShellPDF\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Icons Directory
Source: "..\icons\*"; DestDir: "{app}\icons"; Flags: ignoreversion recursesubdirs createallsubdirs
; Installer Scripts Directory
Source: "..\installer\*"; DestDir: "{app}\installer"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icons\app.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\icons\app.ico"; Tasks: desktopicon

[Run]
; Register Context Menu upon Setup Finish
Filename: "{app}\{#MyAppExeName}"; Parameters: "--register-context-menu"; StatusMsg: "Registering Windows Explorer context menu entries..."; Tasks: contextmenu
; Option to launch app after installation
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Unregister Context Menu prior to Uninstall
Filename: "{app}\{#MyAppExeName}"; Parameters: "--unregister-context-menu"; StatusMsg: "Removing Windows Explorer context menu entries..."

[Code]
// Helper function to check if AppData user settings should be preserved
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Log('ShellPDF uninstalled. User preferences in AppData were preserved.');
  end;
end;
