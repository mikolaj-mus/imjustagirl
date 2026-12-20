; Inno Setup script for the Windows installer: dist\imjustagirl-windows-setup.exe
; Built by tools\build_windows.ps1, which passes /DAppVersion=x.y.z.
; Installs for the current user only, so no administrator prompt.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; keep AppId the same forever: it is how Windows recognises updates and the uninstaller
AppId={{5d85f0a0-7496-42bf-8663-0d89eaea5296}
AppName=imjustagirl
AppVersion={#AppVersion}
AppVerName=imjustagirl {#AppVersion}
AppPublisher=Mikolaj Mus
AppPublisherURL=https://mikolaj-mus.github.io/imjustagirl/
DefaultDirName={localappdata}\Programs\imjustagirl
DefaultGroupName=imjustagirl
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=imjustagirl-windows-setup
SetupIconFile=..\build\icon.ico
UninstallDisplayIcon={app}\imjustagirl.exe
UninstallDisplayName=imjustagirl
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\imjustagirl\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\imjustagirl"; Filename: "{app}\imjustagirl.exe"
Name: "{userdesktop}\imjustagirl"; Filename: "{app}\imjustagirl.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\imjustagirl.exe"; Description: "Meet your hamster now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; the hamster lives in the tray, so close it before its files are removed
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im imjustagirl.exe"; Flags: runhidden; RunOnceId: "StopHamster"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { launch at login and the saved name and settings }
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'imjustagirl');
    RegDeleteKeyIncludingSubkeys(HKEY_CURRENT_USER, 'Software\imjustagirl');
  end;
end;
