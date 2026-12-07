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
