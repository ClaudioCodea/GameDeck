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
CPU_TEMP_NAMES = ("CPU Package", "Core Max", "Core Average", "CPU Core", "Core (Tctl/Tdie)", "CPU (Tctl/Tdie)")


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
    return None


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
    for kind in ("/gpu-nvidia", "/gpu-amd", "/gpu-intel"):
        for prefix, g in sorted(gpus.items()):
            if prefix.startswith(kind):
                mb = lambda v: round(v / 1024, 2) if v is not None else None
                return {"name": g["name"], "usage": g.get("usage"), "temp": g.get("temp"),
                        "vram_used": mb(g.get("used")), "vram_total": mb(g.get("total"))}
    return None


def cpu_clock(t):
    """Reloj promedio de los núcleos del CPU en MHz (para saber si está bajando su velocidad)."""
    vals = []
    for path, n in sensors(t):
        sid = n["SensorId"]
        if "/clock/" in sid and ("cpu" in sid.split("/")[1]) and str(n.get("Text", "")).startswith("CPU Core"):
            v = num(n.get("Value"))
            if v:
                vals.append(v)
    return sum(vals) / len(vals) if vals else None
