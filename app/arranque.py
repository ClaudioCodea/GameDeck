"""
Preparación automática al iniciar (versión instalable):
cerrar copias anteriores, regla del firewall, arranque con Windows y LibreHardwareMonitor.
"""
import base64
import os
import shutil
import subprocess
import sys

import psutil

import rutas

TASK = "GameDeck"
LEGACY_TASKS = ("PC Control", "Control de PC iPad")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _ps(script):
    """Corre PowerShell sin problemas de comillas (comando codificado)."""
    enc = base64.b64encode(script.encode("utf-16-le")).decode()
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", enc],
                          capture_output=True, timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)


def kill_old():
    me = psutil.Process()
    # nunca cerrar esta copia ni a quien la lanzó (lanzador de Python, venv, etc.)
    keep = {me.pid} | {p.pid for p in me.parents()} | {c.pid for c in me.children(recursive=True)}
    exe = os.path.normcase(sys.executable)
    for p in psutil.process_iter(["pid", "exe", "cmdline"]):
        if p.info["pid"] in keep:
            continue
        try:
            same_exe = rutas.FROZEN and os.path.normcase(p.info.get("exe") or "") == exe
            dev = (not rutas.FROZEN) and "server.py" in " ".join(p.info.get("cmdline") or []) \
                and "python" in (p.info.get("exe") or "").lower()
            if same_exe or dev:
                p.kill()
        except psutil.Error:
            pass
    for p in psutil.process_iter(["name"]):
        if (p.info.get("name") or "").lower().startswith("presentmon"):
            try:
                p.kill()
            except psutil.Error:
                pass


def firewall(port):
    r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={TASK}"],
                       capture_output=True, creationflags=NO_WINDOW)
    if r.returncode != 0:
        subprocess.run(["netsh", "advfirewall", "firewall", "add", "rule", f"name={TASK}", "dir=in",
                        "action=allow", "protocol=TCP", f"localport={port}"],
                       capture_output=True, creationflags=NO_WINDOW)


def startup_task():
    """Tarea programada: abre el programa al iniciar sesión, con permisos y sin preguntar.

    PowerShell se puede quedar colgado al registrar la tarea si corre sin consola y con la
    salida redirigida, así que el script se guarda en un .ps1 y se corre en su propia
    ventana (oculta), que deja el resultado en arranque.log.
    """
    if not rutas.FROZEN:
        return  # en desarrollo lo hace iniciar.bat
    exe = sys.executable.replace("'", "''")
    log = rutas.app("arranque.log").replace("'", "''")
    ps1 = rutas.app("arranque.ps1")
    unregister = "".join(f"  Unregister-ScheduledTask -TaskName '{old}' -Confirm:$false -ErrorAction SilentlyContinue\n"
                         for old in LEGACY_TASKS if old != TASK)
    script = f"""$log = '{log}'
try {{
  $user = "$env:USERDOMAIN\\$env:USERNAME"
  $a = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument '/c start "" /min "{exe}"'
  $t = New-ScheduledTaskTrigger -AtLogOn -User $user
  $t.Delay = 'PT30S'
  $p = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
  $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
  Register-ScheduledTask -TaskName '{TASK}' -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null
{unregister}  "$(Get-Date) OK: inicio automatico listo para $user" | Out-File $log -Append -Encoding utf8
}} catch {{
  "$(Get-Date) ERROR inicio automatico: $($_.Exception.Message)" | Out-File $log -Append -Encoding utf8
}}
"""
    try:
        with open(ps1, "w", encoding="utf-8-sig") as f:
            f.write(script)
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                          "-File", ps1], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("[Arranque] Configurando inicio automático (resultado en arranque.log)")
    except OSError as e:
        print(f"[Arranque] No pude configurar el inicio automático: {e}")


def start_lhm():
    exe = rutas.app("LibreHardwareMonitor", "LibreHardwareMonitor.exe")
    if not os.path.isfile(exe):
        return
    cfg = rutas.app("LibreHardwareMonitor", "LibreHardwareMonitor.config")
    if not os.path.isfile(cfg) and os.path.isfile(rutas.res("lhm.config")):
        shutil.copyfile(rutas.res("lhm.config"), cfg)
    running = any((p.info.get("name") or "").lower() == "librehardwaremonitor.exe"
                  for p in psutil.process_iter(["name"]))
    if not running:
        subprocess.Popen([exe], cwd=os.path.dirname(exe))


def restart():
    """Relanza el programa con la tarea programada (la copia nueva cierra esta)."""
    for name in (TASK,) + LEGACY_TASKS:
        r = subprocess.run(["schtasks", "/run", "/tn", name], capture_output=True, creationflags=NO_WINDOW)
        if r.returncode == 0:
            return True
    return False


def prepare(port):
    try:
        kill_old()
        firewall(port)
        start_lhm()
    except Exception as e:
        print(f"[Arranque] {e}")
