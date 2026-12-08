; Instalador de GameDeck (Inno Setup 6)
; Se compila en GitHub Actions:  iscc /DMyAppVersion=1.0.3 installer\gamedeck.iss
; Espera el programa ya compilado en dist\GameDeck (PyInstaller + PresentMon + LibreHardwareMonitor).

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#define MyAppName "GameDeck"
#define MyAppExe "GameDeck.exe"
#define MyAppURL "https://github.com/ClaudioCodea/GameDeck"

[Setup]
AppId={{6E3F7A52-1C4B-4D8E-9A21-5B7C0D9E4F13}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher=ClaudioCodea
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
InfoBeforeFile=antes.txt
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=GameDeckSetup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=no

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "inicio"; Description: "Abrir GameDeck al iniciar Windows (recomendado)"
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"; Flags: unchecked
Name: "pawnio"; Description: "Instalar PawnIO (controlador gratuito de código abierto, necesario para la temperatura del CPU y los ventiladores)"; Check: not PawnIOInstalado
Name: "gamebar"; Description: "Instalar Xbox Game Bar desde Microsoft Store (necesaria para los botones de grabar)"; Check: not GameBarInstalada

[Files]
Source: "..\dist\GameDeck\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[INI]
Filename: "{group}\GameDeck - Conectar iPad.url"; Section: "InternetShortcut"; Key: "URL"; String: "http://localhost:8080/bienvenida"

[Icons]
Name: "{group}\GameDeck"; Filename: "{app}\{#MyAppExe}"
Name: "{group}\Desinstalar GameDeck"; Filename: "{uninstallexe}"
Name: "{autodesktop}\GameDeck"; Filename: "{app}\{#MyAppExe}"; Tasks: escritorio

[Run]
Filename: "{cmd}"; Parameters: "/c winget install --id namazso.PawnIO --exact --source winget --accept-package-agreements --accept-source-agreements --silent"; StatusMsg: "Instalando PawnIO (sensores del CPU y ventiladores)..."; Flags: runhidden waituntilterminated; Tasks: pawnio
Filename: "{cmd}"; Parameters: "/c winget install --id 9NZKPSTSNW4P --source msstore --accept-package-agreements --accept-source-agreements --silent"; StatusMsg: "Instalando Xbox Game Bar desde Microsoft Store..."; Flags: runhidden waituntilterminated runasoriginaluser; Tasks: gamebar
Filename: "{app}\{#MyAppExe}"; Parameters: "--bienvenida"; Description: "Abrir GameDeck y conectar mi iPad"; Flags: postinstall nowait shellexec runascurrentuser skipifsilent
; Actualización silenciosa desde el panel: volver a abrir GameDeck al terminar
Filename: "{app}\{#MyAppExe}"; Parameters: "--actualizado"; Flags: nowait runascurrentuser; Check: WizardSilent

[UninstallRun]
Filename: "{app}\{#MyAppExe}"; Parameters: "--desinstalar"; Flags: runhidden waituntilterminated; RunOnceId: "GameDeckDesinstalar"

[UninstallDelete]
Type: files; Name: "{group}\GameDeck - Conectar iPad.url"
Type: filesandordirs; Name: "{app}"

[Code]
function GameBarInstalada: Boolean;
begin
  { Las teclas de grabar las atiende Game Bar por el protocolo ms-gamebar }
  Result := RegKeyExists(HKEY_CLASSES_ROOT, 'ms-gamebar');
end;

function PawnIOInstalado: Boolean;
begin
  { LibreHardwareMonitor 0.9.5+ usa el controlador PawnIO para leer el CPU y la tarjeta madre }
  Result := RegKeyExists(HKEY_LOCAL_MACHINE, 'SYSTEM\CurrentControlSet\Services\PawnIO');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  { Al actualizar: cerrar la copia abierta (ventiladores a automático) para poder reemplazar archivos }
  if FileExists(ExpandConstant('{app}\{#MyAppExe}')) then
    Exec(ExpandConstant('{app}\{#MyAppExe}'), '--detener', '', SW_HIDE, ewWaitUntilTerminated, Code);
  { Una copia abierta desde otra carpeta (versión portátil) también ocuparía el puerto }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im {#MyAppExe}', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Inicio: String;
begin
  if CurStep = ssPostInstall then
  begin
    if WizardIsTaskSelected('inicio') then Inicio := 'true' else Inicio := 'false';
    SaveStringToFile(ExpandConstant('{app}\opciones.json'), '{"inicio": ' + Inicio + '}', False);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Datos: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Datos := ExpandConstant('{userappdata}\GameDeck');
    if DirExists(Datos) and not UninstallSilent then
      if MsgBox('¿Borrar también tus botones, PIN y portadas?' + #13#10 + '(' + Datos + ')' + #13#10#13#10 +
                'Elige No si vas a volver a instalar GameDeck.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Datos, True, True, True);
  end;
end;
