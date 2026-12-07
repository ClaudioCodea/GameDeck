"""
botones.json: crea la configuración inicial y mantiene la lista de juegos al día.

- Los juegos detectados llevan "clave" (steam:123, xbox:..., epic:...).
- Los botones sin "clave" son tuyos (ISMC, Steam, Big Picture...) y nunca se tocan.
- "ocultos" guarda las claves de los juegos que no quieres ver.
"""
import json
import os
import shutil
import threading

import biblioteca
import rutas

CONFIG = rutas.data("botones.json")
DEFAULT = rutas.res("default_botones.json")
_lock = threading.Lock()


def load():
    with open(CONFIG, encoding="utf-8-sig") as f:
        return json.load(f)


def save(cfg):
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG)


def _games_group(cfg):
    groups = cfg.setdefault("grupos", [])
    for g in groups:
        if g.get("mostrar") == "juego":
            return g
    for g in groups:
        if g.get("titulo", "").lower() == "juegos":
            g["mostrar"] = "juego"
            return g
    g = {"titulo": "Juegos", "mostrar": "juego", "botones": []}
    groups.insert(0, g)
    return g


def _norm(s):
    return os.path.normcase(os.path.normpath(os.path.expandvars(str(s or "")))).rstrip("\\/") if s else ""


def rescan():
    """Vuelve a buscar juegos y actualiza el grupo Juegos sin perder tus cambios."""
    with _lock:
        cfg = load()
        group = _games_group(cfg)
        hidden = set(cfg.get("ocultos", []))
        found = biblioteca.detect()
        by_key = {g["clave"]: g for g in found}

        # Adoptar juegos que ya tenías puestos a mano (mismo lanzador o misma carpeta)
        for b in group["botones"]:
            if b.get("clave"):
                continue
            for g in found:
                if b.get("abrir", "").lower() == g["abrir"].lower() or (
                        b.get("carpeta") and not b.get("argumento") and _norm(b["carpeta"]) == _norm(g["carpeta"])):
                    b["clave"] = g["clave"]
                    break

        existing = {b["clave"]: b for b in group["botones"] if b.get("clave")}
        games = []
        for key, g in by_key.items():
            if key in hidden:
                continue
            b = existing.get(key, {"texto": g["texto"], "icono": "gamepad", "clave": key})
            b["abrir"], b["carpeta"] = g["abrir"], g["carpeta"]
            games.append(b)
        manual = [b for b in group["botones"] if not b.get("clave")]
        manual_games = [b for b in manual if b.get("carpeta")]
        others = [b for b in manual if not b.get("carpeta")]
        group["botones"] = sorted(games + manual_games, key=lambda b: b.get("texto", "").casefold()) + others

        cfg["detectados"] = [{"clave": g["clave"], "texto": g["texto"], "origen": g["origen"]} for g in found]
        save(cfg)
        print(f"[Juegos] {len(found)} juegos encontrados, {len(games)} visibles")
        return cfg


def ensure():
    """Primera vez: crea botones.json con la configuración base y busca juegos."""
    if not os.path.exists(CONFIG):
        shutil.copyfile(DEFAULT, CONFIG)
        print("[Config] botones.json creado")
    try:
        rescan()
    except Exception as e:
        print(f"[Config] No pude buscar juegos: {e}")


def games_settings():
    cfg = load()
    hidden = set(cfg.get("ocultos", []))
    return [dict(g, visible=g["clave"] not in hidden) for g in cfg.get("detectados", [])]


def set_visible(key, visible):
    with _lock:
        cfg = load()
        if key not in {g["clave"] for g in cfg.get("detectados", [])}:
            raise ValueError("ese juego no está en la lista")
        hidden = set(cfg.get("ocultos", []))
        (hidden.discard if visible else hidden.add)(key)
        cfg["ocultos"] = sorted(hidden)
        save(cfg)
    rescan()
