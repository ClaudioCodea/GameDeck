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


OBS_ACTIONS = {"grabar": "Grabar (iniciar/detener)", "pausa": "Pausar grabación", "transmitir": "Transmitir (iniciar/detener)",
               "repeticion": "Guardar repetición", "camara": "Cámara virtual", "escena:": "Cambiar a la escena…"}
STEP_KINDS = ("teclas", "abrir", "sistema", "obs", "esperar")
MAX_STEPS = 10


def steps_text(steps):
    """Pasos guardados → texto del editor (una línea por paso)."""
    lines = []
    for st in steps or []:
        k = next((k for k in STEP_KINDS if k in st), None)
        if k == "teclas":
            lines.append("teclas: " + "+".join(st["teclas"]))
        elif k:
            lines.append(f"{k}: {st[k]}")
    return "\n".join(lines)


def parse_steps(text, vk_code):
    """Texto del editor → pasos. Cada línea: 'teclas: ctrl+c', 'abrir: ...', 'sistema: mic_silenciar',
    'obs: grabar', 'esperar: 2' (segundos)."""
    steps = []
    for n, raw in enumerate(str(text or "").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if ":" not in line:
            raise ValueError(f"línea {n}: empieza con teclas:, abrir:, sistema:, obs: o esperar:")
        k, v = line.split(":", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "teclas":
            keys = [x.strip().lower() for x in v.replace(" ", "+").split("+") if x.strip()]
            if not keys or len(keys) > 5:
                raise ValueError(f"línea {n}: de 1 a 5 teclas, por ejemplo ctrl+shift+m")
            for x in keys:
                vk_code(x)
            steps.append({"teclas": keys})
        elif k == "abrir":
            if not v:
                raise ValueError(f"línea {n}: escribe qué abrir")
            steps.append({"abrir": v[:500]})
        elif k == "sistema":
            if v not in SYSTEM or v in ("suspender", "apagar"):
                raise ValueError(f"línea {n}: acción del sistema no válida en pasos")
            steps.append({"sistema": v})
        elif k == "obs":
            if v not in OBS_ACTIONS and not v.startswith("escena:"):
                raise ValueError(f"línea {n}: acción de OBS no válida (grabar, pausa, transmitir, repeticion, camara o escena: nombre)")
            steps.append({"obs": v[:120]})
        elif k == "esperar":
            try:
                secs = float(v.replace(",", "."))
            except ValueError:
                raise ValueError(f"línea {n}: escribe los segundos, por ejemplo esperar: 2")
            steps.append({"esperar": max(0.1, min(30.0, secs))})
        else:
            raise ValueError(f"línea {n}: «{k}» no se reconoce")
        if len(steps) > MAX_STEPS:
            raise ValueError(f"máximo {MAX_STEPS} pasos")
    if not steps:
        raise ValueError("escribe al menos un paso")
    return steps


def editor_view():
    """Grupos y botones tal como están en botones.json, marcando los juegos que se detectan solos."""
    cfg = load()
    out = []
    for gi, g in enumerate(cfg.get("grupos", [])):
        bs = []
        for bi, b in enumerate(g.get("botones", [])):
            kind = next((k for k in ("teclas", "abrir", "sistema", "obs", "pasos") if k in b), "")
            val = "+".join(b["teclas"]) if kind == "teclas" else steps_text(b["pasos"]) if kind == "pasos" else b.get(kind, "")
            bs.append({"i": bi, "texto": b.get("texto", ""), "icono": b.get("icono", ""), "tipo": kind, "valor": val,
                       "confirmar": bool(b.get("confirmar")), "carpeta": b.get("carpeta", ""),
                       "auto": bool(b.get("clave"))})
        out.append({"i": gi, "titulo": g.get("titulo", ""), "juegos": g.get("mostrar") == "juego",
                    "especial": g.get("mostrar", ""), "botones": bs})
    return {"grupos": out, "iconos": sorted(ICONS), "sistema": SYSTEM, "obs": OBS_ACTIONS}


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
    elif kind == "obs":
        if val not in OBS_ACTIONS and not (val.startswith("escena:") and val[7:].strip()):
            raise ValueError("elige qué hacer en OBS (o escribe el nombre de la escena)")
        out["obs"] = val[:120]
    elif kind == "pasos":
        out["pasos"] = parse_steps(b.get("valor", ""), vk_code)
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
