"""Lectura compartida de LibreHardwareMonitor (servidor web local, puerto 8085)."""
import json
import re
import threading
import time
import urllib.request

URL = "http://127.0.0.1:8085/data.json"
_cache = {"t": 0.0, "tree": None}
_lock = threading.Lock()
_NUM = re.compile(r"-?\d+(?:[.,]\d+)?")
# Intel: "CPU Package". AMD Ryzen: "Core (Tctl/Tdie)" (o Tdie/Tctl por separado, o por CCD).
CPU_TEMP_NAMES = ("CPU Package", "Core (Tdie)", "Core (Tctl/Tdie)", "CPU (Tctl/Tdie)", "Core (Tctl)",
                  "CCDs Max (Tdie)", "CCD1 (Tdie)", "Core Max", "Core Average", "CPU Core", "CPU Cores")
_CORE_CLOCK = re.compile(r"^(CPU )?Core #\d+")
MIN_VRAM_GB = 1.0     # menos que esto es memoria reservada de una gráfica integrada, no VRAM real


def num(v):
    m = _NUM.search(str(v or ""))
    return float(m.group().replace(",", ".")) if m else None


def tree(max_age=0.8):
    """Árbol de sensores (se pide como mucho una vez por segundo)."""
    with _lock:
        if time.time() - _cache["t"] < max_age:
            return _cache["tree"]
        try:
            with urllib.request.urlopen(URL, timeout=0.6) as r:
                _cache["tree"] = json.load(r)
        except Exception:
            _cache["tree"] = None
        _cache["t"] = time.time()
        return _cache["tree"]


def sensors(t):
    """[(ruta de textos, nodo)] de todos los sensores con SensorId."""
    out = []

    def walk(n, path):
        p = path + [n.get("Text", "")]
        if n.get("SensorId"):
            out.append((p, n))
        for c in n.get("Children", []):
            walk(c, p)

    if t:
        walk(t, [])
    return out


def cpu_temp(t):
    found = {}
    for path, n in sensors(t):
        if "/temperature/" in n["SensorId"] and not n["SensorId"].startswith("/gpu"):
            if n.get("Text") in CPU_TEMP_NAMES and n.get("Text") not in found:
                found[n["Text"]] = num(n.get("Value"))
    for name in CPU_TEMP_NAMES:
        if found.get(name) is not None:
            return found[name]
    # Último recurso: la mayor temperatura del CPU que no sea "distancia al límite" (Intel)
    vals = [num(n.get("Value")) for path, n in sensors(t)
            if "/temperature/" in n["SensorId"] and "cpu" in n["SensorId"].split("/")[1]
            and "distance" not in str(n.get("Text", "")).lower()]
    vals = [v for v in vals if v is not None and 5 < v < 125]
    return max(vals) if vals else None


def gpu(t):
    """GPU por LHM (para AMD, Intel o NVIDIA sin NVML). Prefiere la tarjeta dedicada."""
    gpus = {}
    for path, n in sensors(t):
        sid = n["SensorId"]
        if not sid.startswith("/gpu-"):
            continue
        prefix = "/".join(sid.split("/")[:3])            # /gpu-amd/0
        g = gpus.setdefault(prefix, {"name": path[-3] if len(path) >= 3 else "GPU"})
        txt, val = n.get("Text", ""), num(n.get("Value"))
        if "/temperature/" in sid and txt in ("GPU Core", "GPU Hot Spot") and "temp" not in g:
            g["temp"] = val
        elif "/load/" in sid and txt in ("GPU Core", "D3D 3D") and "usage" not in g:
            g["usage"] = val
        elif txt in ("GPU Memory Used", "D3D Dedicated Memory Used") and "used" not in g:
            g["used"] = val
        elif txt in ("GPU Memory Total", "D3D Dedicated Memory Total") and "total" not in g:
            g["total"] = val
    if not gpus:
        return None

    def rank(item):
        prefix, g = item
        dedicated = (g.get("total") or 0) / 1024 >= MIN_VRAM_GB and "integrated" not in prefix
        vendor = next((i for i, k in enumerate(("/gpu-nvidia", "/gpu-amd", "/gpu-intel")) if prefix.startswith(k)), 9)
        # primero la tarjeta dedicada (la que mueve los juegos), luego la marca, luego la de más VRAM
        return (not dedicated, vendor, -(g.get("total") or 0), prefix)

    prefix, g = sorted(gpus.items(), key=rank)[0]
    total = (g.get("total") or 0) / 1024
    if total < MIN_VRAM_GB:     # integrada: usa la RAM del sistema, no tiene VRAM propia que vigilar
        used = total = None
    else:
        used = round(g["used"] / 1024, 2) if g.get("used") is not None else None
        total = round(total, 2)
    return {"name": g["name"], "usage": g.get("usage"), "temp": g.get("temp"),
            "vram_used": used, "vram_total": total, "id": prefix}


def cpu_clock(t):
    """Reloj promedio de los núcleos del CPU en MHz (para saber si está bajando su velocidad)."""
    vals = []
    for path, n in sensors(t):
        sid = n["SensorId"]
        # Intel: "CPU Core #1"; AMD: "Core #1"
        if "/clock/" in sid and ("cpu" in sid.split("/")[1]) and _CORE_CLOCK.match(str(n.get("Text", ""))):
            v = num(n.get("Value"))
            if v:
                vals.append(v)
    return sum(vals) / len(vals) if vals else None


def gpu_temp(t):
    """Temperatura de la GPU principal según LHM (cualquier marca)."""
    g = gpu(t)
    return g.get("temp") if g else None


def power(t):
    """Consumo en vatios: {"cpu": W, "gpu": W} según LHM (None si no se puede leer)."""
    out = {"cpu": None, "gpu": None}
    for path, n in sensors(t):
        sid, txt = n["SensorId"], str(n.get("Text", ""))
        if "/power/" not in sid:
            continue
        kind = sid.split("/")[1]
        if "cpu" in kind and out["cpu"] is None and txt in ("CPU Package", "Package"):
            out["cpu"] = num(n.get("Value"))
        elif kind.startswith("gpu") and out["gpu"] is None and txt in ("GPU Package", "GPU Power", "GPU Core", "GPU Total"):
            out["gpu"] = num(n.get("Value"))
    return out
