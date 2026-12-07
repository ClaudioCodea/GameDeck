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


# ------------------------------------------------------------------- Editor de botones
ICONS = {"gamepad", "window", "chat", "prev", "next", "playpause", "voldown", "volup", "mute", "camera",
         "record", "micoff", "chart", "globe", "folder", "lock", "moon", "power", "key", "tv", "headoff",
         "micdown", "micup", "rewind", "min", "full", "front", "close", "stop", "tune", "bolt", "star"}
SYSTEM = {"mic_silenciar": "Silenciar micrófono", "mic_subir": "Subir micrófono", "mic_bajar": "Bajar micrófono",
          "bloquear": "Bloquear la PC", "suspender": "Suspender", "apagar": "Apagar"}


def editor_view():
    """Grupos y botones tal como están en botones.json, marcando los juegos que se detectan solos."""
    cfg = load()
    out = []
    for gi, g in enumerate(cfg.get("grupos", [])):
        bs = []
        for bi, b in enumerate(g.get("botones", [])):
            kind = "teclas" if "teclas" in b else "abrir" if "abrir" in b else "sistema" if "sistema" in b else ""
            val = "+".join(b["teclas"]) if kind == "teclas" else b.get(kind, "")
            bs.append({"i": bi, "texto": b.get("texto", ""), "icono": b.get("icono", ""), "tipo": kind, "valor": val,
                       "confirmar": bool(b.get("confirmar")), "carpeta": b.get("carpeta", ""),
                       "auto": bool(b.get("clave"))})
        out.append({"i": gi, "titulo": g.get("titulo", ""), "juegos": g.get("mostrar") == "juego",
                    "especial": g.get("mostrar", ""), "botones": bs})
    return {"grupos": out, "iconos": sorted(ICONS), "sistema": SYSTEM}


def _check_button(b, vk_code, games):
    texto = str(b.get("texto", "")).strip()[:40]
    if not texto:
        raise ValueError("ponle un nombre al botón")
    out = {"texto": texto}
    icono = b.get("icono") or ("gamepad" if games else "key")
    if icono not in ICONS:
        raise ValueError("ese icono no existe")
    out["icono"] = icono
    kind, val = b.get("tipo"), str(b.get("valor", "")).strip()
    if kind == "teclas":
        keys = [k.strip().lower() for k in val.replace(" ", "+").split("+") if k.strip()]
        if not keys or len(keys) > 5:
            raise ValueError("escribe de 1 a 5 teclas, por ejemplo ctrl+shift+m")
        for k in keys:
            vk_code(k)            # lanza error si la tecla no existe
        out["teclas"] = keys
    elif kind == "abrir":
        if not val or len(val) > 500:
            raise ValueError("escribe qué abrir: un programa, una carpeta o un enlace")
        out["abrir"] = val
    elif kind == "sistema":
        if val not in SYSTEM:
            raise ValueError("esa acción del sistema no existe")
        out["sistema"] = val
    else:
        raise ValueError("elige qué hace el botón")
    if b.get("confirmar") or out.get("sistema") in ("suspender", "apagar"):
        out["confirmar"] = True
    carpeta = str(b.get("carpeta", "")).strip()
    if games and carpeta:
        out["carpeta"] = carpeta[:500]
    return out


def edit(op, data, vk_code):
    """Cambios del editor del panel. Los juegos detectados no se editan aquí (se ocultan en Ajustes)."""
    with _lock:
        cfg = load()
        groups = cfg.setdefault("grupos", [])

        def group(i):
            try:
                return groups[int(i)]
            except (ValueError, IndexError, TypeError):
                raise ValueError("ese grupo ya no existe")

        def button(g, i):
            try:
                b = g["botones"][int(i)]
            except (ValueError, IndexError, TypeError, KeyError):
                raise ValueError("ese botón ya no existe")
            if b.get("clave"):
                raise ValueError("los juegos encontrados se ocultan o muestran en la lista de juegos")
            return b

        if op == "btn_save":
            g = group(data.get("grupo"))
            nb = _check_button(data.get("boton") or {}, vk_code, g.get("mostrar") == "juego")
            if data.get("idx") is None:
                g.setdefault("botones", []).append(nb)
            else:
                old = button(g, data["idx"])
                for k in ("portada", "portada_posicion", "argumento"):   # conservar lo que el editor no toca
                    if k in old:
                        nb[k] = old[k]
                g["botones"][int(data["idx"])] = nb
        elif op == "btn_delete":
            g = group(data.get("grupo"))
            button(g, data.get("idx"))
            g["botones"].pop(int(data["idx"]))
        elif op == "btn_move":
            g = group(data.get("grupo"))
            i, j = int(data.get("idx")), int(data.get("idx")) + (1 if data.get("dir") == 1 else -1)
            button(g, i)
            if 0 <= j < len(g["botones"]) and not g["botones"][j].get("clave"):
                g["botones"][i], g["botones"][j] = g["botones"][j], g["botones"][i]
        elif op == "group_add":
            t = str(data.get("titulo", "")).strip()[:24]
            if not t:
                raise ValueError("ponle nombre al grupo")
            groups.append({"titulo": t, "botones": []})
        elif op == "group_rename":
            t = str(data.get("titulo", "")).strip()[:24]
            if not t:
                raise ValueError("ponle nombre al grupo")
            group(data.get("grupo"))["titulo"] = t
        elif op == "group_delete":
            g = group(data.get("grupo"))
            if g.get("mostrar"):
                raise ValueError("este grupo es especial y no se puede borrar")
            groups.remove(g)
        elif op == "group_move":
            i = int(data.get("grupo"))
            j = i + (1 if data.get("dir") == 1 else -1)
            group(i)
            if 0 <= j < len(groups):
                groups[i], groups[j] = groups[j], groups[i]
        else:
            raise ValueError("operación desconocida")
        save(cfg)
    if op == "btn_save" and group_is_games(data.get("grupo")):
        rescan()               # mantiene el orden alfabético de los juegos


def group_is_games(i):
    try:
        return load()["grupos"][int(i)].get("mostrar") == "juego"
    except Exception:
        return False
