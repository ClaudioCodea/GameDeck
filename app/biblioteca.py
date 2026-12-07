"""
Detecta los juegos instalados: Steam, Xbox / Game Pass y Epic Games.
Cada juego trae: clave, texto, abrir (cómo lanzarlo), carpeta (para saber si está abierto) y origen.
"""
import glob
import hashlib
import html
import json
import os
import re
import string

# ------------------------------------------------------------------- Steam
SKIP_NAME = re.compile(r"steamworks|redistributable|proton|steam linux runtime|steamvr|soundtrack|"
                       r"dedicated server|\bsdk\b|benchmark|wallpaper engine", re.I)
SKIP_IDS = {"228980", "1070560", "1391110", "1628350", "1493710", "250820", "1826330", "2180100"}


def _vdf(text, key):
    return re.findall(r'"%s"\s+"([^"]*)"' % re.escape(key), text, re.I)


def _steam_root():
    try:
        import winreg

        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        return winreg.QueryValueEx(k, "SteamPath")[0]
    except Exception:
        for p in (r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"):
            if os.path.isdir(p):
                return p
    return None


def steam():
    root = _steam_root()
    if not root:
        return []
    libs = {os.path.normcase(os.path.normpath(root))}
    try:
        with open(os.path.join(root, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            for p in _vdf(f.read(), "path"):
                libs.add(os.path.normcase(os.path.normpath(p.replace("\\\\", "\\"))))
    except OSError:
        pass
    out = []
    for lib in libs:
        for man in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
            try:
                with open(man, encoding="utf-8", errors="replace") as f:
                    t = f.read()
            except OSError:
                continue
            g = lambda k: (_vdf(t, k) or [""])[0]
            aid, name, inst = g("appid"), g("name"), g("installdir")
            if not aid or not name or aid in SKIP_IDS or SKIP_NAME.search(name):
                continue
            out.append({"clave": f"steam:{aid}", "texto": name, "abrir": f"steam://rungameid/{aid}",
                        "carpeta": os.path.join(lib, "steamapps", "common", inst), "origen": "Steam"})
    return out


# ------------------------------------------------------------------- Xbox / Game Pass
_ALPHA = "0123456789abcdefghjkmnpqrstvwxyz"


def package_family(name, publisher):
    """Nombre de familia del paquete (Name_hash), igual que lo calcula Windows."""
    h = hashlib.sha256(publisher.encode("utf-16-le")).digest()[:8]
    bits = "".join(f"{b:08b}" for b in h) + "0"
    return name + "_" + "".join(_ALPHA[int(bits[i:i + 5], 2)] for i in range(0, 65, 5))


def xbox():
    out = []
    for d in string.ascii_uppercase:
        base = f"{d}:\\XboxGames"
        if not os.path.isdir(base):
            continue
        for game in sorted(os.listdir(base)):
            man = os.path.join(base, game, "Content", "appxmanifest.xml")
            if not os.path.isfile(man):
                continue
            try:
                with open(man, encoding="utf-8-sig", errors="replace") as f:
                    t = f.read()
            except OSError:
                continue
            ident = re.search(r"<Identity\b[^>]*>", t)
            app = re.search(r'<Application\b[^>]*\bId="([^"]+)"', t)  # los DLC no tienen <Application>
            if not ident or not app:
                continue
            n = re.search(r'\bName="([^"]+)"', ident.group())
            p = re.search(r'\bPublisher="([^"]+)"', ident.group())
            if not n or not p:
                continue
            pfn = package_family(n.group(1), html.unescape(p.group(1)))
            out.append({"clave": "xbox:" + n.group(1), "texto": game,
                        "abrir": f"shell:AppsFolder\\{pfn}!{app.group(1)}",
                        "carpeta": os.path.join(base, game), "origen": "Xbox"})
    return out


# ------------------------------------------------------------------- Epic Games
def epic():
    d = os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "Epic", "EpicGamesLauncher", "Data", "Manifests")
    out = []
    for item in glob.glob(os.path.join(d, "*.item")):
        try:
            with open(item, encoding="utf-8", errors="replace") as f:
                j = json.load(f)
        except Exception:
            continue
        if j.get("bIsIncompleteInstall"):
            continue
        if j.get("MainGameAppName") and j.get("MainGameAppName") != j.get("AppName"):
            continue  # DLC
        cats = [c.lower() for c in j.get("AppCategories", ["games"])]
        if "games" not in cats:
            continue
        ns, it, an = j.get("CatalogNamespace"), j.get("CatalogItemId"), j.get("AppName")
        if not (ns and it and an):
            continue
        out.append({"clave": "epic:" + an, "texto": j.get("DisplayName") or an,
                    "abrir": f"com.epicgames.launcher://apps/{ns}%3A{it}%3A{an}?action=launch&silent=true",
                    "carpeta": j.get("InstallLocation") or "", "origen": "Epic"})
    return out


# ------------------------------------------------------------------- Todo junto
def detect():
    found, seen = [], set()
    for fn in (steam, xbox, epic):
        try:
            for g in fn():
                if g["clave"] not in seen:
                    seen.add(g["clave"])
                    found.append(g)
        except Exception as e:
            print(f"[Juegos] {fn.__name__}: {e}")
    found.sort(key=lambda g: g["texto"].casefold())
    return found


# ------------------------------------------------------------------- Estado de Steam
def _vdf_parse(text):
    """Lector mínimo de archivos VDF de Steam (llaves y valores entre comillas)."""
    import re as _re

    tokens = _re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text)
    root, stack, key = {}, [], None
    cur = root
    for s, brace in tokens:
        if brace == "{":
            new = {}
            if key is not None:
                cur[key] = new
            stack.append(cur)
            cur, key = new, None
        elif brace == "}":
            cur = stack.pop() if stack else root
            key = None
        elif key is None:
            key = s
        else:
            cur[key] = s
            key = None
    return root


def _libraries():
    root = _steam_root()
    if not root:
        return root, []
    libs = {os.path.normcase(os.path.normpath(root))}
    try:
        with open(os.path.join(root, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace") as f:
            for p in _vdf(f.read(), "path"):
                libs.add(os.path.normcase(os.path.normpath(p.replace("\\\\", "\\"))))
    except OSError:
        pass
    return root, sorted(libs)


def steam_updates():
    """{appid: {"estado": "actualizando"|"pausada"|"pendiente", "progreso": 0-100|None}} de los juegos con actualización."""
    _, libs = _libraries()
    out = {}
    for lib in libs:
        for man in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
            try:
                with open(man, encoding="utf-8", errors="replace") as f:
                    t = f.read()
            except OSError:
                continue
            g = lambda k: (_vdf(t, k) or ["0"])[0]
            try:
                flags = int(g("StateFlags"))
                to_dl, done = int(g("BytesToDownload")), int(g("BytesDownloaded"))
            except ValueError:
                continue
            aid = g("appid")
            prog = round(done / to_dl * 100) if to_dl else None
            # Banderas de Steam: 2 falta actualizar, 256 actualizando, 512 en pausa,
            # 1048576 descargando, 2097152 preparando, 4194304 aplicando
            if flags & (256 | 1048576 | 2097152 | 4194304):
                out[aid] = {"estado": "actualizando", "progreso": prog}
            elif flags & 512:
                out[aid] = {"estado": "pausada", "progreso": prog or None}
            elif flags & 2:
                out[aid] = {"estado": "pendiente", "progreso": None}
    return out


def steam_playtime():
    """{appid: {"minutos": n, "ultima": timestamp}} según Steam (del usuario que usó Steam más recientemente)."""
    root, _ = _libraries()
    if not root:
        return {}
    files = glob.glob(os.path.join(root, "userdata", "*", "config", "localconfig.vdf"))
    if not files:
        return {}
    path = max(files, key=os.path.getmtime)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            data = _vdf_parse(f.read())
    except OSError:
        return {}
    node = data
    for k in ("UserLocalConfigStore", "Software", "Valve", "Steam"):
        node = next((v for kk, v in node.items() if kk.lower() == k.lower() and isinstance(v, dict)), {})
    apps = next((v for kk, v in node.items() if kk.lower() == "apps" and isinstance(v, dict)), {})
    out = {}
    for aid, a in apps.items():
        if not isinstance(a, dict):
            continue
        try:
            mins = int(a.get("Playtime", 0) or 0)
            last = int(a.get("LastPlayed", 0) or 0)
        except ValueError:
            continue
        if mins or last:
            out[aid] = {"minutos": mins, "ultima": last}
    return out
