"""
Actualizaciones de GameDeck desde las versiones publicadas en GitHub (las mismas que descarga la página web).

- Revisa cada 6 horas (o cuando lo pides) si hay una versión nueva.
- Si hay un parche desde tu versión, baja solo los archivos que cambiaron, revisa su SHA-256
  contra el manifiesto, los reemplaza y GameDeck se reinicia solo.
- Si no hay parche (vienes de una versión vieja), usa el instalador completo en modo silencioso.
- Tus datos (botones, PIN, perfiles, portadas) están en otra carpeta y no se tocan.

Windows no deja sobrescribir un programa abierto, pero sí renombrarlo: cada archivo viejo se
renombra a *.gdold, se escribe el nuevo y los .gdold se borran en el siguiente arranque.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

import rutas

REPO = "ClaudioCodea/GameDeck"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
EVERY = 6 * 3600
UA = {"User-Agent": "GameDeck-actualizador", "Accept": "application/vnd.github+json"}
OPTS = rutas.data("actualizaciones.json")
OLD = ".gdold"

state = {"actual": None, "ultima": None, "notas": "", "estado": "sin_revisar", "progreso": None,
         "error": None, "revisado": None, "metodo": None, "tamano": None}
_release = {}
_lock = threading.Lock()


# ------------------------------------------------------------------ utilidades
def _ver(v):
    out = []
    for part in str(v).lstrip("v").split("-")[0].split("."):
        try:
            out.append(int(part))
        except ValueError:
            out.append(0)
    # Una beta (1.0.6-beta.1) va antes que la versión final (1.0.6), y la beta 2 después de la beta 1
    _, guion, pre = str(v).partition("-")
    num = pre.rsplit(".", 1)[-1]
    return tuple((out + [0] * 3)[:3]) + (0 if guion else 1, int(num) if num.isdecimal() else 0)


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _download(url, size=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    buf = io.BytesIO()
    with urllib.request.urlopen(req, timeout=60) as r:
        total = size or int(r.headers.get("Content-Length") or 0)
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            buf.write(chunk)
            if total:
                state["progreso"] = min(99, round(buf.tell() / total * 100))
    return buf.getvalue()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _opts():
    try:
        with open(OPTS, encoding="utf-8-sig") as f:
            o = json.load(f)
        return o if isinstance(o, dict) else {}
    except (OSError, ValueError):
        return {}


def _set_opt(key, value):
    o = _opts()
    o[key] = bool(value)
    with open(OPTS, "w", encoding="utf-8") as f:
        json.dump(o, f)


def auto_enabled():
    return bool(_opts().get("auto", True))


def set_auto(on):
    _set_opt("auto", on)


def beta_enabled():
    """Canal beta: también avisa de versiones de prueba (por ejemplo 1.0.7-beta.1)."""
    return bool(_opts().get("beta", False))


def set_beta(on):
    _set_opt("beta", on)


def installed():
    """Instalado con GameDeckSetup.exe (tiene desinstalador) o versión portátil."""
    return os.path.exists(rutas.app("unins000.exe"))


# ------------------------------------------------------------------ buscar
def _newest():
    """Con el canal beta: la versión más alta publicada, sea estable o de prueba (y que ya tenga archivos)."""
    rels = json.loads(_get(API.rsplit("/", 1)[0] + "?per_page=20"))
    rels = [r for r in rels if not r.get("draft") and r.get("assets")]
    if not rels:
        return {}
    return max(rels, key=lambda r: _ver(r.get("tag_name", "")))


def check(version):
    """Consulta la última versión publicada. No descarga nada."""
    state["actual"] = version
    with _lock:
        state.update(estado="buscando", error=None)
        try:
            rel = _newest() if beta_enabled() else json.loads(_get(API))
        except Exception as e:
            state.update(estado="error", error="No pude consultar las versiones en GitHub: " + str(e))
            return dict(state)
        tag = rel.get("tag_name", "")
        assets = {a["name"]: a for a in rel.get("assets", [])}
        _release.clear()
        _release.update(tag=tag, assets=assets)
        state.update(ultima=tag.lstrip("v"), beta=bool(rel.get("prerelease")), notas=(rel.get("body") or "").strip()[:4000],
                     revisado=round(time.time()))
        # Una versión recién creada aún no tiene archivos mientras GitHub la compila: no avisar todavía.
        if not tag or _ver(tag) <= _ver(version) or not assets:
            state.update(estado="al_dia", metodo=None, tamano=None)
            return dict(state)
        patch = assets.get(f"GameDeck-parche-desde-{version}.zip")
        if patch and "manifest.json" in assets:
            state.update(estado="disponible", metodo="parche", tamano=patch.get("size"))
        elif installed() and "GameDeckSetup.exe" in assets:
            state.update(estado="disponible", metodo="instalador", tamano=assets["GameDeckSetup.exe"].get("size"))
        else:
            state.update(estado="disponible", metodo="manual", tamano=None)
        return dict(state)


def start_auto(version):
    def loop():
        time.sleep(60)
        while True:
            if auto_enabled():
                check(version)
                if state["estado"] == "disponible":
                    print(f"[Actualización] Hay una versión nueva: {state['ultima']} (abre el panel para instalarla)")
            time.sleep(EVERY)
    threading.Thread(target=loop, daemon=True).start()


# ------------------------------------------------------------------ instalar
def _apply_patch(data, manifest):
    z = zipfile.ZipFile(io.BytesIO(data))
    changes = json.loads(z.read("cambios.json"))
    if changes.get("desde") != state["actual"]:
        raise ValueError("el parche no es para tu versión")
    files = manifest.get("archivos", {})
    # 1) revisar todo antes de tocar nada
    payload = {}
    for rel in changes.get("archivos", {}):
        blob = z.read("archivos/" + rel)
        if rel not in files or _sha(blob) != files[rel]["sha256"]:
            raise ValueError(f"el archivo {rel} llegó dañado; no se cambió nada")
        payload[rel] = blob
    base = os.path.realpath(rutas.APP)
    # 2) reemplazar (renombrando lo que esté abierto)
    for rel, blob in payload.items():
        dest = os.path.realpath(os.path.join(base, rel))
        if not dest.startswith(base + os.sep):
            raise ValueError("ruta inválida en el parche")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.exists(dest):
            old = dest + OLD
            if os.path.exists(old):
                os.remove(old)
            os.replace(dest, old)
        with open(dest, "wb") as f:
            f.write(blob)
    for rel in changes.get("borrar", []):
        dest = os.path.realpath(os.path.join(base, rel))
        if dest.startswith(base + os.sep) and os.path.exists(dest):
            try:
                os.replace(dest, dest + OLD)
            except OSError:
                pass


def _log(msg, aviso=False):
    try:
        import seguridad
        seguridad.log(msg, aviso=aviso)
    except Exception:
        pass


def install(on_restart):
    """Descarga e instala la versión nueva. on_restart(): cerrar esta copia y abrir la nueva."""
    if state["estado"] != "disponible":
        raise ValueError("no hay una actualización pendiente")
    if not rutas.FROZEN:
        raise ValueError("en modo de desarrollo actualiza con git")
    assets = _release.get("assets", {})
    method = state["metodo"]
    if method == "manual":
        raise ValueError("descarga la versión nueva desde la página de GameDeck")

    def run():
        try:
            state.update(estado="descargando", progreso=0, error=None)
            manifest = json.loads(_get(assets["manifest.json"]["browser_download_url"]))
            if method == "parche":
                a = assets[f"GameDeck-parche-desde-{state['actual']}.zip"]
                data = _download(a["browser_download_url"], a.get("size"))
                state.update(estado="instalando", progreso=None)
                _apply_patch(data, manifest)
                _log(f"Actualización aplicada (parche): {state['actual']} → {state['ultima']}")
                print(f"[Actualización] Parche aplicado: {state['actual']} → {state['ultima']}. Reiniciando…")
                on_restart([sys.executable, "--actualizado"])
            else:
                a = assets["GameDeckSetup.exe"]
                data = _download(a["browser_download_url"], a.get("size"))
                if _sha(data) != (manifest.get("instalador") or {}).get("sha256"):
                    raise ValueError("el instalador llegó dañado; no se instaló nada")
                _log(f"Actualización descargada y verificada (instalador): {state['actual']} → {state['ultima']}")
                state.update(estado="instalando", progreso=None)
                path = rutas.data("GameDeckSetup.exe")
                with open(path, "wb") as f:
                    f.write(data)
                # El instalador cierra esta copia (--detener), reemplaza todo y vuelve a abrir GameDeck
                subprocess.Popen([path, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-"],
                                 creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        except Exception as e:
            state.update(estado="error", progreso=None, error=str(e))
            _log(f"Actualización fallida: {e}", aviso=True)
            print(f"[Actualización] {e}")

    threading.Thread(target=run, daemon=True).start()


def cleanup():
    """Al arrancar: borrar los archivos viejos que quedaron de la última actualización."""
    for base, _, names in os.walk(rutas.APP):
        for n in names:
            if n.endswith(OLD):
                try:
                    os.remove(os.path.join(base, n))
                except OSError:
                    pass
    try:
        os.remove(rutas.data("GameDeckSetup.exe"))
    except OSError:
        pass
