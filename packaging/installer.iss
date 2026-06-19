[Setup]
AppName=Jarvis AI
AppVersion=1.0.0
DefaultDirName={autopf}\JarvisAI
DefaultGroupName=Jarvis AI
UninstallDisplayIcon={app}\JarvisAI.exe
Compression=lzma2
SolidCompression=yes
OutputDir=userdocs:Inno Setup Examples Output
OutputBaseFilename=JarvisAI_Installer

[Files]
Source: "dist\JarvisAI.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Jarvis AI"; Filename: "{app}\JarvisAI.exe"
Name: "{commondesktop}\Jarvis AI"; Filename: "{app}\JarvisAI.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop icon"; GroupDescription: "Additional icons:"
