"""
Perfiles por juego: al abrir un juego se aplica su configuración y al cerrarlo todo regresa como estaba.

Un perfil puede fijar (cada cosa es opcional; lo que no elijas no se toca):
  ventiladores: "auto" | "silencioso" | "maximo"
  plan:         id del plan de energía de Windows
  audio:        id de la salida de audio
  gpu_power:    límite de energía de la GPU en vatios

Antes de aplicar se guarda cómo estaba la PC en perfil_restaurar.json, así se puede regresar
aunque GameDeck se cierre a media partida.
"""
import json
import os
import threading

import componentes
import conexiones
import rutas

FILE = rutas.data("perfiles.json")
RESTORE = rutas.data("perfil_restaurar.json")
FANS = ("auto", "silencioso", "maximo")
_lock = threading.Lock()


def _read(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def all_profiles():
    return _read(FILE, {})


def get(key):
    return all_profiles().get(key) or {}


def clean(p):
    """Deja solo valores válidos; lo vacío significa 'no tocar'."""
    out = {}
    if p.get("ventiladores") in FANS:
        out["ventiladores"] = p["ventiladores"]
    if p.get("plan"):
        out["plan"] = str(p["plan"])[:64]
    if p.get("audio"):
        out["audio"] = str(p["audio"])[:300]
    if p.get("gpu_power") not in (None, ""):
        out["gpu_power"] = round(float(p["gpu_power"]))
    return out


def save(key, profile):
    if not key:
        raise ValueError("falta el juego")
    with _lock:
        allp = all_profiles()
        p = clean(profile or {})
        if p:
            allp[key] = p
        else:
            allp.pop(key, None)
        _write(FILE, allp)
    return p


def options():
    """Lo que se puede elegir en el editor de perfiles."""
    out = {"planes": [], "salidas": [], "gpu_power": None}
    try:
        out["planes"] = [{"id": p["id"], "name": p["name"]} for p in componentes.plans()]
    except Exception:
        pass
    try:
        out["salidas"] = [{"id": d["id"], "name": d["name"]} for d in conexiones.run(conexiones.list_devices, conexiones.RENDER)]
    except Exception:
        pass
    gp = componentes.gpu_power()
    if gp:
        out["gpu_power"] = {"min": round(gp["min"]), "max": round(gp["max"]), "default": round(gp["default"])}
    return out


# ------------------------------------------------------------------ aplicar y regresar
def _snapshot(p):
    snap = {}
    if "ventiladores" in p:
        snap["ventiladores"] = dict(componentes._manual)
    if "plan" in p:
        act = [x["id"] for x in componentes.plans() if x["active"]]
        if act:
            snap["plan"] = act[0]
    if "audio" in p:
        cur = [d["id"] for d in conexiones.run(conexiones.list_devices, conexiones.RENDER) if d["default"]]
        if cur:
            snap["audio"] = cur[0]
    if "gpu_power" in p:
        gp = componentes.gpu_power()
        if gp:
            snap["gpu_power"] = round(gp["limit"])
    return snap


def _apply(p, log):
    steps = []
    if "ventiladores" in p:
        steps.append(("ventiladores", lambda: componentes.preset(p["ventiladores"])))
    if "plan" in p:
        steps.append(("plan de energía", lambda: componentes.set_plan(p["plan"])))
    if "audio" in p:
        steps.append(("salida de audio", lambda: conexiones.run(conexiones.set_default, p["audio"])))
    if "gpu_power" in p:
        steps.append(("límite de la GPU", lambda: componentes.set_gpu_power(p["gpu_power"])))
    for name, fn in steps:
        try:
            fn()
        except Exception as e:
            print(f"[Perfil] {log}: no pude cambiar {name}: {e}")


def _restore(snap):
    if "ventiladores" in snap:
        try:
            componentes.preset("auto")
            for cid, v in snap["ventiladores"].items():
                componentes.set_fan(cid, v)
        except Exception as e:
            print(f"[Perfil] ventiladores: {e}")
    rest = {k: v for k, v in snap.items() if k != "ventiladores"}
    _apply(rest, "regresando")


def on_game_start(key):
    p = get(key)
    if not p:
        return
    with _lock:
        if os.path.exists(RESTORE):       # ya hay un perfil aplicado: no encimar
            return
        snap = _snapshot(p)
        _write(RESTORE, {"clave": key, "antes": snap})
    _apply(p, key)
    print(f"[Perfil] Aplicado el perfil de {key}")


def on_game_end(key=None):
    with _lock:
        data = _read(RESTORE, None)
        if not data:
            return
        try:
            os.remove(RESTORE)
        except OSError:
            pass
    _restore(data.get("antes") or {})
    print(f"[Perfil] PC de regreso a como estaba antes de {data.get('clave')}")


def restore_leftover(game_running):
    """Al iniciar GameDeck: si quedó un perfil aplicado y ya no hay juego abierto, regresar todo."""
    if os.path.exists(RESTORE) and not game_running():
        on_game_end()


FAN_TXT = {"auto": "ventiladores automáticos", "silencioso": "ventiladores silenciosos", "maximo": "ventiladores al máximo"}


def label(key):
    """Texto corto del perfil de un juego, para el historial de partidas (None si no tiene)."""
    p = get(key)
    if not p:
        return None
    parts = []
    if p.get("ventiladores"):
        parts.append(FAN_TXT.get(p["ventiladores"], p["ventiladores"]))
    if p.get("plan"):
        try:
            name = next((x["name"] for x in componentes.plans() if x["id"] == p["plan"]), None)
        except Exception:
            name = None
        parts.append(name or "plan de energía")
    if p.get("gpu_power"):
        parts.append(f"GPU {p['gpu_power']} W")
    if p.get("audio"):
        parts.append("salida de audio")
    return " · ".join(parts) or None


# ------------------------------------------------------------------ recomendación según el hardware
_HIGH_PLAN = ("máximo rendimiento", "maximo rendimiento", "ultimate performance", "alto rendimiento", "high performance")
_BAL_PLAN = ("equilibrado", "balanced")


def _find_plan(plans, names):
    for n in names:
        for p in plans:
            if n in p["name"].lower():
                return p
    return None


def recommend(key, history_items=None):
    """Perfil sugerido para un juego según tu PC y cómo le fue en partidas anteriores.
    Devuelve {"perfil": {...}, "razones": [...]} con explicaciones en lenguaje sencillo."""
    import psutil

    perfil, why = {}, []
    sessions = [h for h in (history_items or []) if h.get("clave") == key][:5]
    cpu_max = max([h["cpu_max"] for h in sessions if h.get("cpu_max") is not None] or [None], key=lambda v: v or 0)
    gpu_max = max([h["gpu_max"] for h in sessions if h.get("gpu_max") is not None] or [None], key=lambda v: v or 0)
    stutters = sum(h.get("tirones") or 0 for h in sessions)
    minutes = sum(h.get("segundos") or 0 for h in sessions) / 60

    try:
        battery = psutil.sensors_battery()
    except Exception:
        battery = None
    laptop = battery is not None

    # 1) Plan de energía
    try:
        plans = componentes.plans()
    except Exception:
        plans = []
    if laptop and not battery.power_plugged:
        bal = _find_plan(plans, _BAL_PLAN)
        if bal:
            perfil["plan"] = bal["id"]
        why.append("Tu laptop está usando la batería: conviene el plan equilibrado y jugar conectado al cargador para tener todo el rendimiento.")
    else:
        high = _find_plan(plans, _HIGH_PLAN)
        if high:
            perfil["plan"] = high["id"]
            why.append(f"Plan «{high['name']}»: evita que Windows baje la velocidad del CPU a media partida.")
        elif plans:
            why.append("Tu PC solo tiene el plan equilibrado (normal en equipos recientes); Windows ya sube el rendimiento solo al jugar.")

    # 2) Ventiladores (solo si hay alguno que se pueda mover)
    try:
        fans = [f for f in componentes.fans()[0] if not f.get("locked")]
    except Exception:
        fans = []
    hot = max(cpu_max or 0, gpu_max or 0)
    if fans:
        if not sessions:
            perfil["ventiladores"] = "auto"
            why.append("Ventiladores automáticos por ahora: cuando juegues una partida veré qué tan caliente se pone y lo ajustaré.")
        elif hot >= 80:
            perfil["ventiladores"] = "maximo"
            why.append(f"En tus partidas llegó a {hot:.0f} °C: con los ventiladores al máximo se mantiene más fresco y no baja su velocidad por calor.")
        elif hot and hot < 65:
            perfil["ventiladores"] = "silencioso"
            why.append(f"Este juego no pasa de {hot:.0f} °C en tu PC: puedes jugar con los ventiladores en silencio.")
        else:
            perfil["ventiladores"] = "auto"
            why.append(f"Temperaturas normales ({hot:.0f} °C como máximo): los ventiladores automáticos bastan.")
    elif laptop:
        why.append("Los ventiladores de tu laptop se manejan solos; si se calienta, úsala sobre una superficie dura o con una base con ventilador.")

    # 3) Límite de energía de la GPU (solo NVIDIA)
    gp = componentes.gpu_power()
    if gp:
        default = round(gp["default"])
        if gpu_max and gpu_max >= 83:
            target = max(round(gp["min"]), round(default * 0.9))
            perfil["gpu_power"] = target
            why.append(f"La GPU llegó a {gpu_max:.0f} °C: bajar su límite a {target} W (de {default} W) la enfría bastante perdiendo muy poco rendimiento.")
        else:
            perfil["gpu_power"] = default
            why.append(f"La GPU con su límite original ({default} W): rinde al máximo sin calentarse de más.")

    # 4) Observaciones que no se arreglan con un perfil
    if sessions and stutters / max(1, minutes) > 0.5:
        why.append("Este juego tiene tirones frecuentes en tu PC: suele ayudar bajar la calidad de texturas o de sombras dentro del juego.")
    try:
        ram = psutil.virtual_memory().total / 2**30
        if ram < 12:
            why.append(f"Tu PC tiene {ram:.0f} GB de RAM: cierra el navegador y otros programas antes de jugar.")
    except Exception:
        pass
    if not sessions:
        why.append("La recomendación mejora cuando hay partidas en el historial de este juego.")
    return {"perfil": clean(perfil), "razones": why, "partidas": len(sessions)}
