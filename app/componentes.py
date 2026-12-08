"""
Componentes: ventiladores (vía LibreHardwareMonitor), plan de energía de Windows
y límite de energía de la GPU (NVML), con protecciones de temperatura.
"""
import atexit
import ctypes
import json
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request

import lhm
import rutas

LHM = "http://127.0.0.1:8085"
CFG = rutas.data("componentes.json")

MIN_PCT = 30          # nunca bajar de aquí en manual
CPU_LIMIT = 88        # °C: si se pasa, todo vuelve a automático
GPU_LIMIT = 83
PRESETS = {"silencioso": 40, "maximo": 100}

_manual = {}          # control_id -> % fijado por nosotros
_protect = {"t": 0, "msg": ""}
_gpu_err = {"msg": ""}
_lock = threading.Lock()


# ------------------------------------------------------------------ utilidades
def _load_cfg():
    try:
        with open(CFG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"nombres": {}}


def _save_cfg(cfg):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def _lhm_tree():
    t = lhm.tree()
    if t is None:
        raise RuntimeError("LibreHardwareMonitor no responde")
    return t


def _num(v):
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(v or ""))
    return float(m.group().replace(",", ".")) if m else None


def _lhm_set(cid, value):
    q = urllib.parse.urlencode({"action": "Set", "id": cid, "value": "null" if value is None else f"{value:.0f}"})
    with urllib.request.urlopen(f"{LHM}/Sensor?{q}", timeout=3) as r:
        r.read()


# ------------------------------------------------------------------ lectura
def _scan():
    """Ventiladores (con su control), temperaturas CPU/GPU."""
    tree = _lhm_tree()
    sensors = {}
    temps = {}

    def walk(n):
        sid = n.get("SensorId")
        if sid:
            sensors[sid] = {"text": n.get("Text", ""), "value": _num(n.get("Value"))}
        for c in n.get("Children", []):
            walk(c)

    walk(tree)
    # Mismos nombres que el panel: Intel ("CPU Package") y AMD Ryzen ("Core (Tctl/Tdie)"), cualquier GPU.
    # Si esto fallara, la protección por calor no funcionaría.
    if lhm.cpu_temp(tree) is not None:
        temps["cpu"] = lhm.cpu_temp(tree)
    g = _nvml_temp()
    if g is None:
        g = lhm.gpu_temp(tree)
    if g is not None:
        temps["gpu"] = g
    return sensors, temps


def _is_nvidia(cid):
    return cid.startswith("/gpu-nvidia")


def _nvml_temp():
    try:
        import pynvml
        return pynvml.nvmlDeviceGetTemperature(pynvml.nvmlDeviceGetHandleByIndex(0), pynvml.NVML_TEMPERATURE_GPU)
    except Exception:
        return None


def fans():
    sensors, temps = _scan()
    cfg = _load_cfg()
    names = cfg.get("nombres", {})
    out = []
    for cid, s in sensors.items():
        if "/control/" not in cid:
            continue
        rpm_s = sensors.get(cid.replace("/control/", "/fan/"))
        rpm = rpm_s["value"] if rpm_s else None
        gpu = "/gpu" in cid
        if not gpu and not rpm:        # cabezal sin ventilador conectado
            continue
        idx = cid.rsplit("/", 1)[-1]
        default = "Ventilador de la GPU" if gpu else f"Ventilador {int(idx) + 1 if idx.isdigit() else idx}"
        pct = s["value"]
        if gpu and _is_nvidia(cid):
            try:
                import pynvml
                pct = pynvml.nvmlDeviceGetFanSpeed(pynvml.nvmlDeviceGetHandleByIndex(0))
            except Exception:
                pass
        out.append({"id": cid, "name": names.get(cid, default), "gpu": gpu, "rpm": rpm,
                    "pct": pct, "manual": _manual.get(cid),
                    "locked": bool(gpu and cfg.get("gpu_bloqueado"))})
    out.sort(key=lambda f: (f["gpu"], f["id"]))
    return out, temps


# ------------------------------------------------------------------ control
def _gpu_fan(value):
    """Ventilador de la GPU por NVML (control oficial de NVIDIA). None = automático."""
    import pynvml

    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    for i in range(pynvml.nvmlDeviceGetNumFans(h)):
        if value is None:
            pynvml.nvmlDeviceSetDefaultFanSpeed_v2(h, i)
        else:
            pynvml.nvmlDeviceSetFanSpeed_v2(h, i, int(value))


def _check_gpu_fan(target, cid=None):
    """Si la tarjeta ignora la orden, se marca como 'solo lectura' y vuelve a automático."""
    time.sleep(6)
    try:
        if cid and not _is_nvidia(cid):     # AMD / Intel: lo que reporta LibreHardwareMonitor
            real = _scan()[0].get(cid, {}).get("value")
            if real is None:
                return
        else:
            import pynvml

            real = pynvml.nvmlDeviceGetFanSpeed(pynvml.nvmlDeviceGetHandleByIndex(0))
    except Exception:
        return
    if abs(real - target) > 15:
        cfg = _load_cfg()
        cfg["gpu_bloqueado"] = True
        _save_cfg(cfg)
        reset_all()
        _gpu_err["msg"] = "Tu tarjeta no permite controlar su ventilador; quedó en automático."
        print("[Componentes]", _gpu_err["msg"])


def _apply(cid, value):
    if _is_nvidia(cid):
        try:
            _gpu_fan(value)
            if value is not None:
                threading.Thread(target=_check_gpu_fan, args=(value, cid), daemon=True).start()
            return
        except Exception as e:
            print(f"[Componentes] NVML ventilador GPU: {e}; uso LibreHardwareMonitor")
    _lhm_set(cid, value)
    if "/gpu" in cid and value is not None:     # AMD / Intel (o NVIDIA sin NVML): comprobar que obedeció
        threading.Thread(target=_check_gpu_fan, args=(value, cid), daemon=True).start()


def set_fan(cid, value):
    fl = {f["id"]: f for f in fans()[0]}
    if cid not in fl:
        raise ValueError("ese ventilador no existe")
    if fl[cid]["locked"]:
        raise ValueError("este ventilador no se puede controlar en tu tarjeta")
    with _lock:
        if value is None:
            _apply(cid, None)
            _manual.pop(cid, None)
        else:
            v = max(MIN_PCT, min(100.0, float(value)))
            _apply(cid, v)
            _manual[cid] = v


def preset(name):
    fl, _ = fans()
    for f in fl:
        if not f["locked"]:
            set_fan(f["id"], None if name == "auto" else PRESETS[name])


def reset_all():
    for cid in list(_manual):
        try:
            _apply(cid, None)
        except Exception:
            pass
        _manual.pop(cid, None)


def rename(cid, name):
    name = str(name or "").strip()[:30]
    cfg = _load_cfg()
    cfg.setdefault("nombres", {})
    if name:
        cfg["nombres"][cid] = name
    else:
        cfg["nombres"].pop(cid, None)
    _save_cfg(cfg)


def _watchdog():
    while True:
        time.sleep(3)
        if not _manual:
            continue
        try:
            _, t = _scan()
        except Exception:
            continue
        hot = []
        if (t.get("cpu") or 0) >= CPU_LIMIT:
            hot.append(f"CPU {t['cpu']:.0f} °C")
        if (t.get("gpu") or 0) >= GPU_LIMIT:
            hot.append(f"GPU {t['gpu']:.0f} °C")
        if hot:
            reset_all()
            _protect.update(t=time.time(), msg="Protección: " + ", ".join(hot) + ". Ventiladores en automático.")
            print("[Componentes]", _protect["msg"])


def fans_auto_now():
    """Todos los ventiladores a automático, una sola vez (lo usa el desinstalador)."""
    for cid in [c for c in _scan()[0] if "/control/" in c and not _is_nvidia(c)]:
        _lhm_set(cid, None)
    try:
        _gpu_fan(None)
    except Exception:
        pass


def _startup_reset():
    """Al arrancar, regresar todo a automático (por si una copia anterior dejó algo fijo)."""
    for _ in range(20):
        try:
            for cid in [c for c in _scan()[0] if "/control/" in c and not _is_nvidia(c)]:
                _lhm_set(cid, None)
            return
        except Exception:
            time.sleep(3)


threading.Thread(target=_startup_reset, daemon=True).start()
threading.Thread(target=_watchdog, daemon=True).start()
atexit.register(reset_all)
try:  # también al cerrar la ventana del servidor
    _HANDLER = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)(lambda ev: (reset_all(), False)[1])
    ctypes.windll.kernel32.SetConsoleCtrlHandler(_HANDLER, True)
except Exception:
    pass


# ------------------------------------------------------------------ plan de energía
def _run(args):
    r = subprocess.run(args, capture_output=True, timeout=10,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.decode("cp850", "replace")


GUID = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\s+\((.+?)\)(\s*\*)?", re.I)


def plans():
    out = []
    for m in GUID.finditer(_run(["powercfg", "/list"])):
        out.append({"id": m.group(1).lower(), "name": m.group(2).strip(), "active": bool(m.group(3))})
    return out


def set_plan(pid):
    if pid not in {p["id"] for p in plans()}:
        raise ValueError("ese plan no existe")
    _run(["powercfg", "/setactive", pid])


# ------------------------------------------------------------------ GPU (NVML)
def gpu_power():
    try:
        import pynvml

        h = pynvml.nvmlDeviceGetHandleByIndex(0)
        lo, hi = pynvml.nvmlDeviceGetPowerManagementLimitConstraints(h)
        cur = pynvml.nvmlDeviceGetPowerManagementLimit(h)
        default = pynvml.nvmlDeviceGetPowerManagementDefaultLimit(h)
        try:
            draw = pynvml.nvmlDeviceGetPowerUsage(h) / 1000
        except Exception:
            draw = None
        if hi <= lo:
            return None
        return {"min": lo / 1000, "max": hi / 1000, "limit": cur / 1000, "default": default / 1000, "draw": draw}
    except Exception:
        return None


def set_gpu_power(watts):
    import pynvml

    h = pynvml.nvmlDeviceGetHandleByIndex(0)
    lo, hi = pynvml.nvmlDeviceGetPowerManagementLimitConstraints(h)
    mw = int(max(lo, min(hi, float(watts) * 1000)))
    pynvml.nvmlDeviceSetPowerManagementLimit(h, mw)


# ------------------------------------------------------------------ discos
def disks():
    """Unidades locales con su espacio usado y, si LHM la da, la temperatura del disco."""
    import psutil

    out = []
    try:
        parts = psutil.disk_partitions(all=False)
    except Exception:
        parts = []
    for p in parts:
        if "cdrom" in p.opts or not p.fstype:
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except Exception:
            continue
        out.append({"unidad": p.mountpoint.rstrip("\\"), "usado": round(u.used / 2**30), "total": round(u.total / 2**30),
                    "pct": round(u.percent)})
    temps = []
    try:
        for path, n in lhm.sensors(lhm.tree()):
            sid = n["SensorId"]
            if "/temperature/" in sid and sid.split("/")[1] in ("nvme", "hdd", "ssd", "storage"):
                v = lhm.num(n.get("Value"))
                if v is not None:
                    temps.append({"nombre": path[-3] if len(path) >= 3 else "Disco", "temp": v})
    except Exception:
        pass
    seen, uniq = set(), []
    for t in temps:                       # un valor por disco (el primero suele ser "Composite")
        if t["nombre"] not in seen:
            seen.add(t["nombre"])
            uniq.append(t)
    return {"unidades": out, "temperaturas": uniq}


# ------------------------------------------------------------------ API
def snapshot():
    try:
        fl, temps = fans()
        err = None
    except Exception as e:
        fl, temps, err = [], {}, "No pude leer LibreHardwareMonitor. ¿Está abierto?"
    try:
        pl = plans()
    except Exception:
        pl = []
    prot = _protect["msg"] if time.time() - _protect["t"] < 600 else ""
    try:
        import arranque
        pawnio = arranque.pawnio_installed()
    except Exception:
        pawnio = None
    return {"fans": fl, "temps": temps, "plans": pl, "gpu_power": gpu_power(),
            "protect": prot, "error": err, "gpu_fan_error": _gpu_err["msg"], "pawnio": pawnio, "discos": disks(), "min": MIN_PCT, "limits": {"cpu": CPU_LIMIT, "gpu": GPU_LIMIT}}


def do(data):
    op = data.get("op")
    if op == "fan":
        v = data.get("value")
        set_fan(str(data.get("id")), None if v in (None, "auto") else float(v))
    elif op == "preset":
        if data.get("name") not in ("auto", "silencioso", "maximo"):
            raise ValueError("preajuste desconocido")
        preset(data["name"])
    elif op == "plan":
        set_plan(str(data.get("id")))
    elif op == "gpu_power":
        set_gpu_power(data.get("value"))
    elif op == "rename":
        if str(data.get("id")) not in {f["id"] for f in fans()[0]}:
            raise ValueError("ese ventilador no existe")
        rename(str(data.get("id")), data.get("name"))
    else:
        raise ValueError("operación desconocida")
