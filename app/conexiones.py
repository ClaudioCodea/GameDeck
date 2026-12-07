"""
Conexiones (Windows): salida/entrada de audio, micrófono, mandos Xbox y Bluetooth.

- Audio y micrófono .... pycaw + comtypes (API de audio de Windows)
- Mandos Xbox .......... XInput (batería y si están conectados)
- Bluetooth ............ PowerShell (encender/apagar radio, desconectar dispositivos)
"""
import ctypes
import json
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor


def _com_init():
    try:
        import comtypes

        comtypes.CoInitialize()
    except Exception:
        pass


# Todo lo de audio corre en un solo hilo (COM lo requiere)
POOL = ThreadPoolExecutor(max_workers=1, initializer=_com_init)


def run(fn, *args, timeout=10):
    return POOL.submit(fn, *args).result(timeout=timeout)


# ------------------------------------------------------------------------ Audio
RENDER, CAPTURE = 0, 1
_policy = None


def _enum():
    from pycaw.pycaw import AudioUtilities

    return AudioUtilities.GetDeviceEnumerator()


def list_devices(flow):
    from pycaw.pycaw import AudioUtilities

    e = _enum()
    try:
        default = e.GetDefaultAudioEndpoint(flow, 0).GetId()
    except Exception:
        default = None
    col = e.EnumAudioEndpoints(flow, 1)  # 1 = solo dispositivos activos
    out = []
    for i in range(col.GetCount()):
        dev = AudioUtilities.CreateDevice(col.Item(i))
        out.append({"id": dev.id, "name": dev.FriendlyName or dev.id, "default": dev.id == default})
    return out


def _policy_config():
    """Interfaz no documentada de Windows para cambiar el dispositivo predeterminado."""
    global _policy
    if _policy is None:
        import comtypes
        from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

        class IPolicyConfig(IUnknown):
            _iid_ = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
            _methods_ = [COMMETHOD([], HRESULT, f"Reservado{i}") for i in range(10)] + [
                COMMETHOD([], HRESULT, "SetDefaultEndpoint",
                          (["in"], ctypes.c_wchar_p, "deviceId"), (["in"], ctypes.c_int, "role")),
                COMMETHOD([], HRESULT, "SetEndpointVisibility",
                          (["in"], ctypes.c_wchar_p, "deviceId"), (["in"], ctypes.c_int, "visible")),
            ]

        _policy = comtypes.CoCreateInstance(
            GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}"),
            interface=IPolicyConfig, clsctx=comtypes.CLSCTX_ALL)
    return _policy


def set_default(device_id):
    pc = _policy_config()
    for role in (0, 1, 2):  # consola, multimedia y comunicaciones
        pc.SetDefaultEndpoint(device_id, role)


def _mic():
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume

    try:
        dev = _enum().GetDefaultAudioEndpoint(CAPTURE, 0)
    except Exception:
        raise ValueError("No hay ningún micrófono conectado")
    iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return ctypes.cast(iface, ctypes.POINTER(IAudioEndpointVolume))


def mic_state():
    v = _mic()
    return {"volume": round(v.GetMasterVolumeLevelScalar() * 100), "muted": bool(v.GetMute())}


def mic_set_volume(pct):
    v = _mic()
    v.SetMasterVolumeLevelScalar(max(0.0, min(100.0, float(pct))) / 100, None)
    if pct > 0 and v.GetMute():
        v.SetMute(0, None)


def mic_step(delta):
    mic_set_volume(round(_mic().GetMasterVolumeLevelScalar() * 100) + delta)


def mic_toggle():
    v = _mic()
    v.SetMute(0 if v.GetMute() else 1, None)


def _audio_snapshot():
    # Cada parte por separado: si no hay micrófono, las salidas igual se muestran
    d, errs = {}, {}
    for key, fn, empty in (("outputs", lambda: list_devices(RENDER), []),
                           ("inputs", lambda: list_devices(CAPTURE), []),
                           ("mic", mic_state, None)):
        try:
            d[key] = fn()
        except Exception as ex:
            d[key], errs[key] = empty, str(ex)
    if errs:
        d["audio_errors"] = errs
    return d


# ----------------------------------------------------------------- Mandos XInput
class _Gamepad(ctypes.Structure):
    _fields_ = [("wButtons", ctypes.c_ushort), ("bLeftTrigger", ctypes.c_ubyte),
                ("bRightTrigger", ctypes.c_ubyte), ("sThumbLX", ctypes.c_short),
                ("sThumbLY", ctypes.c_short), ("sThumbRX", ctypes.c_short), ("sThumbRY", ctypes.c_short)]


class _State(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_ulong), ("Gamepad", _Gamepad)]


class _Battery(ctypes.Structure):
    _fields_ = [("BatteryType", ctypes.c_ubyte), ("BatteryLevel", ctypes.c_ubyte)]


LEVELS = ["vacía", "baja", "media", "llena"]


def pads():
    try:
        xi = ctypes.windll.xinput1_4
    except Exception:
        return []
    out = []
    for i in range(4):
        st = _State()
        if xi.XInputGetState(i, ctypes.byref(st)) != 0:
            out.append({"slot": i + 1, "connected": False})
            continue
        b = _Battery()
        xi.XInputGetBatteryInformation(i, 0, ctypes.byref(b))
        if b.BatteryType == 1:
            bat = "cable"
        elif b.BatteryType in (2, 3) and b.BatteryLevel < 4:
            bat = LEVELS[b.BatteryLevel]
        else:
            bat = None
        out.append({"slot": i + 1, "connected": True, "battery": bat})
    return out


# -------------------------------------------------------------------- Bluetooth
PS_HEAD = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$t) {
  $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
[Windows.Devices.Radios.Radio, Windows.System.Devices, ContentType = WindowsRuntime] | Out-Null
function Get-BtRadio {
  $null = Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus])
  $all = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
  $all | Where-Object { $_.Kind -eq 'Bluetooth' } | Select-Object -First 1 }
"""

PS_STATUS = PS_HEAD + r"""
$on = $null
try { $r = Get-BtRadio; if ($r) { $on = ([string]$r.State -eq 'On') } } catch {}
$devs = @()
try {
  $devs = @(Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue |
    Where-Object { $_.InstanceId -match '^(BTHENUM|BTHLE)\\DEV_' } | ForEach-Object {
      $c = $null
      try {
        $p = Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName '{83DA6326-97A6-4088-9453-A1923F573B29} 15' -ErrorAction Stop
        if ($p.Type -ne 'Empty') { $c = [bool]$p.Data }
      } catch {}
      [pscustomobject]@{ id = $_.InstanceId; name = $_.FriendlyName; connected = $c }
    })
} catch {}
[pscustomobject]@{ on = $on; devices = $devs } | ConvertTo-Json -Depth 4 -Compress
"""

PS_POWER = PS_HEAD + r"""
$r = Get-BtRadio
if (-not $r) { throw 'No encontré el Bluetooth de la PC' }
$s = if ($env:BT_ON -eq '1') { [Windows.Devices.Radios.RadioState]::On } else { [Windows.Devices.Radios.RadioState]::Off }
"$(Await ($r.SetStateAsync($s)) ([Windows.Devices.Radios.RadioAccessStatus]))"
"""

# Desactivar y reactivar el dispositivo corta la conexión; el mando se puede volver a
# conectar después con el botón Xbox.
PS_DISCONNECT = r"""
$ErrorActionPreference = 'Stop'
Disable-PnpDevice -InstanceId $env:DEV_ID -Confirm:$false
Start-Sleep -Milliseconds 1500
Enable-PnpDevice -InstanceId $env:DEV_ID -Confirm:$false
'ok'
"""


def _ps(script, env=None, timeout=25):
    e = dict(os.environ)
    e.update(env or {})
    r = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, timeout=timeout, env=e,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RuntimeError(err[0] if err else "PowerShell falló")
    return r.stdout.decode("utf-8", "replace").strip()


_bt = {"t": 0.0, "busy": False, "data": {"available": False, "on": None, "devices": []}}


def _refresh_bt():
    try:
        raw = json.loads(_ps(PS_STATUS) or "{}")
        devs = raw.get("devices") or []
        if isinstance(devs, dict):
            devs = [devs]
        # Un mismo aparato puede salir dos veces (varios nodos); se deja uno por dirección
        uniq = {}
        for d in devs:
            if not d.get("id"):
                continue
            m = re.search(r"DEV_([0-9A-F]{12})", d["id"], re.I)
            k = m.group(1).upper() if m else d["id"]
            if k not in uniq or (d.get("connected") and not uniq[k].get("connected")):
                uniq[k] = d
        _bt["data"] = {"available": True, "on": raw.get("on"), "devices": list(uniq.values())}
    except Exception as ex:
        _bt["data"] = dict(_bt["data"], error=str(ex))
    finally:
        _bt["t"], _bt["busy"] = time.time(), False


def bt_set_power(on, wait=12):
    """Enciende o apaga el Bluetooth.

    Radio.SetStateAsync se queda colgado si lo llama un proceso con permisos de
    administrador (como GameDeck), así que el cambio lo hace un PowerShell lanzado
    por explorer.exe, que corre con los permisos normales del usuario.
    """
    import tempfile

    folder = os.path.join(tempfile.gettempdir(), "GameDeck")
    os.makedirs(folder, exist_ok=True)
    name = "bt_encender" if on else "bt_apagar"
    ps1, bat = os.path.join(folder, name + ".ps1"), os.path.join(folder, name + ".bat")
    with open(ps1, "w", encoding="utf-8-sig") as f:
        f.write(PS_POWER.replace("$env:BT_ON -eq '1'", "$true" if on else "$false"))
    with open(bat, "w", encoding="ascii", newline="\r\n") as f:
        f.write('@start "" /min powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%s"\n' % ps1)
    subprocess.Popen(["explorer.exe", bat])
    end = time.time() + wait
    while time.time() < end:
        time.sleep(1.5)
        try:
            if json.loads(_ps(PS_STATUS, timeout=10) or "{}").get("on") is on:
                return
        except Exception:
            pass
    raise ValueError("Windows no cambió el Bluetooth. Inténtalo desde la configuración de Windows.")


def bt_status(max_age=8):
    # Se consulta solo cuando el iPad tiene abierta la pestaña, y en segundo plano
    if time.time() - _bt["t"] > max_age and not _bt["busy"]:
        _bt["busy"] = True
        threading.Thread(target=_refresh_bt, daemon=True).start()
    return _bt["data"]


# ------------------------------------------------------------------ API pública
def snapshot():
    d = {"outputs": [], "inputs": [], "mic": None, "pads": pads(), "bt": bt_status()}
    try:
        d.update(run(_audio_snapshot, timeout=5))
    except Exception as ex:
        d["audio_error"] = str(ex)
    return d


def do(op, data):
    if op in ("set_output", "set_input"):
        flow = RENDER if op == "set_output" else CAPTURE
        dev_id = data.get("id")
        if dev_id not in {d["id"] for d in run(list_devices, flow)}:
            raise ValueError("ese dispositivo ya no está disponible")
        run(set_default, dev_id)
    elif op == "mic_volume":
        run(mic_set_volume, float(data.get("value", 0)))
    elif op == "mic_mute":
        run(mic_toggle)
    elif op == "bt_power":
        on = bool(data.get("on"))
        bt_set_power(on)
        _bt["data"] = dict(_bt["data"], on=on)  # el panel lo ve al instante
        _bt["t"] = 0
    elif op == "bt_disconnect":
        dev_id = data.get("id")
        if dev_id not in {d["id"] for d in _bt["data"]["devices"]}:
            raise ValueError("ese dispositivo ya no está disponible")
        _ps(PS_DISCONNECT, {"DEV_ID": dev_id})
        _bt["t"] = 0
    else:
        raise ValueError("operación desconocida")
