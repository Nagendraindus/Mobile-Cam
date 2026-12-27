[Setup]
AppName=PhoneCam
AppPublisher=Deep
SetupIconFile=..\desktop\phonecam.ico
UninstallDisplayIcon={app}\PhoneCamDesktop.exe
AppVersion=1.0
DefaultDirName={autopf}\PhoneCam
DefaultGroupName=PhoneCam
PrivilegesRequired=admin
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\dist
OutputBaseFilename=PhoneCamSetup
CloseApplicationsFilter=*.exe

[Files]
Source: "..\dist\PhoneCamDesktop.exe"; DestDir: "{app}"
Source: "..\driver\*"; DestDir: "{app}\driver"; Flags: onlyifdoesntexist uninsrestartdelete

[Icons]
Name: "{group}\PhoneCam"; Filename: "{app}\PhoneCamDesktop.exe"
Name: "{autodesktop}\PhoneCam"; Filename: "{app}\PhoneCamDesktop.exe"

[Run]
Filename: "{syswow64}\regsvr32.exe"; Parameters: "/s ""/i:UnityCaptureName=PhoneCam"" ""{app}\driver\UnityCaptureFilter32.dll"""
Filename: "{sys}\regsvr32.exe"; Parameters: "/s ""/i:UnityCaptureName=PhoneCam"" ""{app}\driver\UnityCaptureFilter64.dll"""
Filename: "{app}\PhoneCamDesktop.exe"; Description: "Open PhoneCam"; Flags: postinstall nowait skipifsilent runasoriginaluser

[UninstallRun]
Filename: "{syswow64}\regsvr32.exe"; Parameters: "/u /s ""{app}\driver\UnityCaptureFilter32.dll"""; RunOnceId: "u32"
Filename: "{sys}\regsvr32.exe"; Parameters: "/u /s ""{app}\driver\UnityCaptureFilter64.dll"""; RunOnceId: "u64"
