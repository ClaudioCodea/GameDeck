"""
GameDeck - servidor
---------------------
Monitor y control de la PC desde un iPad, celular o cualquier navegador de tu red local:
http://<ip-de-tu-pc>:8080  (los botones piden el PIN de pin.txt)

Fuentes de datos:
  - CPU uso / RAM ........ psutil
  - GPU .................. NVML (NVIDIA) o LibreHardwareMonitor (AMD, Intel)
  - Temperaturas ......... LibreHardwareMonitor (servidor web local, puerto 8085)
  - FPS .................. PresentMon (de Intel)
"""
import atexit
import csv
import glob
import hashlib
import html
import ipaddress
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psutil

import rutas
import codigo
import remoto
import obs
import medios
import lhm
import biblioteca
import arranque
import configuracion
import conexiones
import juego
import componentes
import perfiles
import actualizar
import supervision

PORT = 8080
def _version():
    """La pone GitHub al compilar (version.txt, desde la etiqueta v1.2.3)."""
    try:
        with open(rutas.res("version.txt"), encoding="utf-8") as f:
            return f.read().strip() or "1.0.3"
    except OSError:
        return "1.0.3"


VERSION = _version()

# ---------------------------------------------------------------- GPU (NVIDIA)
try:
    import pynvml

    pynvml.nvmlInit()
    GPU = pynvml.nvmlDeviceGetHandleByIndex(0)
    GPU_NAME = pynvml.nvmlDeviceGetName(GPU)
    if isinstance(GPU_NAME, bytes):
        GPU_NAME = GPU_NAME.decode()
except Exception as e:  # sin NVIDIA, sin driver o sin el paquete
    GPU, GPU_NAME = None, "GPU"
    print(f"[GPU] No pude leer la GPU NVIDIA: {e}")


def cpu_name():
    try:
        import winreg

        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                           r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except Exception:
        import platform

        return platform.processor() or "CPU"


def is_admin():
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return True  # fuera de Windows no aplica


# ------------------------------------------------------------- FPS (PresentMon)
IGNORE_APPS = {"dwm.exe", "<error>", "<unknown>", "explorer.exe"}
FRAME_COLS = ("MsBetweenPresents", "FrameTime", "MsBetweenAppStart", "MsBetweenDisplayChange")


class FpsReader(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.frames = deque()  # (tiempo, app, ms)
        self.lock = threading.Lock()
        self.status = "starting"
        self.proc = None
        atexit.register(self.stop)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def run(self):
        while True:
            exes = sorted(glob.glob(rutas.app("PresentMon*.exe")) + glob.glob(rutas.app("tools", "PresentMon*.exe")))
            if not exes:
                self.status = "no_presentmon"
                time.sleep(5)
                continue
            try:
                self.read(exes[-1])
            except Exception as e:
                print(f"[FPS] {e}")
            self.status = "error" if is_admin() else "no_admin"
            time.sleep(5)

    def read(self, exe):
        cmd = [exe, "--output_stdout", "--no_console_stats",
               "--stop_existing_session", "--session_name", "MonitorIPad"]
        self.proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            bufsize=1, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        col = None
        for row in csv.reader(self.proc.stdout):
            if col is None:
                if row and row[0] == "Application":
                    col = next((row.index(c) for c in FRAME_COLS if c in row), None)
                    if col is None:
                        raise RuntimeError("PresentMon no trae columna de frametime")
                    self.status = "idle"
                continue
            if len(row) <= col or row[0].lower() in IGNORE_APPS:
                continue
            try:
                ms = float(row[col])
            except ValueError:
                continue
            if not 0 < ms < 1000:
                continue
            now = time.time()
            with self.lock:
                self.frames.append((now, row[0], ms))
                while self.frames and now - self.frames[0][0] > 5:
                    self.frames.popleft()
        raise RuntimeError("PresentMon se cerró")

    def since(self, app, t0):
        """Frametimes [(tiempo, ms)] de una app posteriores a t0."""
        if not app:
            return []
        with self.lock:
            return [(t, ms) for t, a, ms in self.frames if t > t0 and a == app]

    def snapshot(self):
        now = time.time()
        with self.lock:
            recent = [f for f in self.frames if now - f[0] <= 2]
            if not recent:
                st = "idle" if self.status in ("idle", "ok") else self.status
                return {"value": None, "low1": None, "app": None, "status": st}
            counts = {}
            for _, app, _ in recent:
                counts[app] = counts.get(app, 0) + 1
            app = max(counts, key=counts.get)  # la app que más cuadros dibuja
            ms2 = [f[2] for f in recent if f[1] == app]
            ms5 = sorted((f[2] for f in self.frames if f[1] == app), reverse=True)
        self.status = "ok"
        n = max(1, len(ms5) // 100)
        return {
            "value": round(1000 / (sum(ms2) / len(ms2)), 1),
            "low1": round(1000 / (sum(ms5[:n]) / n), 1),  # 1% low de los últimos 5 s
            "app": app,
            "status": "ok",
        }


# --------------------------------------------------------------------- Muestreo
STATE = {}
SUP = supervision.Supervisor()
SUP.on_game_start = perfiles.on_game_start
SUP.on_game_end = perfiles.on_game_end
SUP.profile_label = perfiles.label

# Motivos por los que una GPU NVIDIA baja su velocidad (NVML)
_THROTTLE = ((0x40, "calor"), (0x20, "calor"), (0x08, "una protección del hardware"), (0x80, "falta de energía"))


def gpu_throttle(usage):
    if GPU is None or (usage or 0) < 30:
        return None
    fn = getattr(pynvml, "nvmlDeviceGetCurrentClocksEventReasons", None) or \
        getattr(pynvml, "nvmlDeviceGetCurrentClocksThrottleReasons", None)
    if not fn:
        return None
    try:
        r = fn(GPU)
    except Exception:
        return None
    names = []
    for bit, name in _THROTTLE:
        if r & bit and name not in names:
            names.append(name)
    return " y ".join(names) or None


def game_key(g):
    """Clave estable del juego abierto (steam:500, xbox:..., o el nombre del botón si lo pusiste a mano)."""
    if not g:
        return None
    b = buttons()["byid"].get(g.get("id")) or {}
    return b.get("clave") or "boton:" + str(b.get("texto") or g.get("label") or "")


# ------------------------------------------------------------ Red, disco y ping
PING = {"ms": None}
PING_HOSTS = (("1.1.1.1", 443), ("8.8.8.8", 443))


def pinger():
    """Latencia a internet: tiempo de abrir una conexión con Cloudflare/Google cada 5 s (no manda datos)."""
    while True:
        best = None
        for host in PING_HOSTS:
            try:
                t0 = time.perf_counter()
                with socket.create_connection(host, timeout=2):
                    pass
                best = round((time.perf_counter() - t0) * 1000)
                break
            except OSError:
                continue
        PING["ms"] = best
        time.sleep(5)


class Rates:
    """Velocidad por segundo de red y disco a partir de los contadores del sistema."""

    def __init__(self):
        self.t, self.net, self.disk = time.time(), self._net(), self._disk()

    @staticmethod
    def _net():
        try:
            c = psutil.net_io_counters()
            return c.bytes_recv, c.bytes_sent
        except Exception:
            return None

    @staticmethod
    def _disk():
        try:
            c = psutil.disk_io_counters()
            return c.read_bytes, c.write_bytes
        except Exception:
            return None

    def sample(self):
        now, net, disk = time.time(), self._net(), self._disk()
        dt = max(0.2, now - self.t)
        rate = lambda a, b: [round(max(0, (b[i] - a[i])) / dt / 1e6, 2) for i in (0, 1)] if a and b else [None, None]
        n, d = rate(self.net, net), rate(self.disk, disk)
        self.t, self.net, self.disk = now, net, disk
        return {"down": n[0], "up": n[1], "ping": PING["ms"]}, {"read": d[0], "write": d[1]}


def gpu_power_now():
    if GPU is None:
        return None
    try:
        return round(pynvml.nvmlDeviceGetPowerUsage(GPU) / 1000)
    except Exception:
        return None


def sampler(fps):
    name = cpu_name()
    psutil.cpu_percent(None)
    global STATE
    last_ft = 0.0
    rates = Rates()
    threading.Thread(target=pinger, daemon=True).start()
    while True:
        t0 = time.time()
        vm = psutil.virtual_memory()
        tree = lhm.tree()
        net, disk = rates.sample()
        pw = lhm.power(tree)
        g_w = gpu_power_now()
        if g_w is not None:
            pw["gpu"] = g_w
        gpu = {"name": GPU_NAME, "usage": None, "temp": None,
               "vram_used": None, "vram_total": None}
        if GPU is None:
            gpu = lhm.gpu(tree) or gpu          # AMD / Intel (o NVIDIA sin NVML)
        else:
            try:
                gpu["usage"] = pynvml.nvmlDeviceGetUtilizationRates(GPU).gpu
                gpu["temp"] = pynvml.nvmlDeviceGetTemperature(GPU, pynvml.NVML_TEMPERATURE_GPU)
                mem = pynvml.nvmlDeviceGetMemoryInfo(GPU)
                gpu["vram_used"] = round(mem.used / 2**30, 2)
                gpu["vram_total"] = round(mem.total / 2**30, 2)
            except Exception:
                pass
        STATE = {
            "cpu": {"name": name, "usage": psutil.cpu_percent(None), "temp": lhm.cpu_temp(tree)},
            "gpu": gpu,
            "ram": {"used": round(vm.used / 2**30, 2), "total": round(vm.total / 2**30, 2)},
            "net": net, "disk": disk,
            "power": {k: (round(v) if v is not None else None) for k, v in pw.items()},
            "fps": fps.snapshot(),
            "t": time.time(),
        }
        try:
            g = WATCHER.current
            frames = fps.since(STATE["fps"].get("app"), last_ft)
            if frames:
                last_ft = frames[-1][0]
            SUP.tick(STATE, frames, g, game_key(g), gpu_throttle(gpu.get("usage")), lhm.cpu_clock(tree))
        except Exception as e:
            print(f"[Supervisión] {e}")
        time.sleep(max(0.0, 1 - (time.time() - t0)))


# ------------------------------------------------------------ Fuera de casa (Tailscale)
def remote_info():
    r = dict(remoto.info())
    r["pc"] = socket.gethostname()
    try:
        r["codigo_local"] = codigo.encode(local_ip(), PIN)
    except ValueError:
        r["codigo_local"] = None
    if r.get("ip"):
        r["url"] = f"http://{r['ip']}:{PORT}/?pin={PIN}"
        try:
            r["codigo"] = codigo.encode(r["ip"], PIN)
        except ValueError:
            r["codigo"] = None
    return r


# ------------------------------------------------------------ Bienvenida
def _check(state, title, detail):
    return (f'<li class="{state}"><i class="dot"></i><div><b>{html.escape(title)}</b>'
            f'<span>{detail}</span></div></li>')


def qrcode_ok():
    try:
        import qrcode.image.svg  # noqa: F401
        return True
    except Exception:
        return False


def welcome_page():
    ip = local_ip()
    url = f"http://{ip}:{PORT}/?pin={PIN}"
    try:
        code = codigo.encode(ip, PIN)
    except ValueError:
        code = "—"
    try:
        import io
        import qrcode
        import qrcode.image.svg

        buf = io.BytesIO()
        qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2).save(buf)
        qr = buf.getvalue().decode("utf-8")
        qr = qr[qr.index("<svg"):]
    except Exception as e:
        qr = f"<p style='color:#000'>No pude crear el código QR ({html.escape(str(e))}).</p>"

    checks = []
    admin = is_admin()
    checks.append(_check("ok" if admin else "bad", "Permisos de administrador",
                         "Listo." if admin else "Sin permisos no hay FPS ni sensores. Cierra GameDeck y ábrelo con clic derecho → Ejecutar como administrador."))
    temp = (STATE.get("cpu") or {}).get("temp")
    pawnio = arranque.pawnio_installed()
    if temp is not None:
        detail = f"Leyendo la CPU a {temp:.0f} °C."
    elif pawnio is False:
        detail = ('Falta <b>PawnIO</b>, el controlador para leer la temperatura del CPU y mover ventiladores. '
                  'Instálalo desde <a href="https://pawnio.eu" target="_blank" rel="noopener">pawnio.eu</a> y reinicia la PC.')
    else:
        detail = "Todavía no hay lecturas. Si sigue así en un minuto, reinicia la PC (el controlador PawnIO a veces lo necesita)."
    checks.append(_check("ok" if temp is not None else "warn", "Sensores de temperatura", detail))
    fps_ok = bool(glob.glob(rutas.app("PresentMon*.exe")))
    checks.append(_check("ok" if fps_ok and admin else "warn", "Medición de FPS (PresentMon)",
                         "Listo: abre un juego y verás sus FPS." if fps_ok and admin else "No se pueden medir FPS (falta PresentMon o permisos)."))
    fw = arranque.firewall_exists()
    checks.append(_check("ok" if fw else "bad", "Firewall de Windows",
                         "Regla “GameDeck” creada: tu iPad puede conectarse." if fw else "No se creó la regla; el iPad no podrá conectarse. Abre GameDeck como administrador."))
    if arranque.opciones().get("inicio") is False:
        checks.append(_check("warn", "Iniciar con Windows", "Desactivado (así lo elegiste). Tendrás que abrir GameDeck a mano."))
    else:
        task = arranque.task_exists()
        checks.append(_check("ok" if task else "warn", "Iniciar con Windows",
                             "Listo: se abre solo al iniciar sesión." if task else "Configurándose… recarga esta página en unos segundos."))
    gb = juego.gamebar_installed()
    checks.append(_check("ok" if gb else "warn", "Xbox Game Bar (para grabar)",
                         "Instalada." if gb else 'No está instalada: los botones de grabar no funcionarán. <a href="ms-windows-store://pdp/?productid=9NZKPSTSNW4P">Instalarla gratis desde Microsoft Store</a>.'))
    try:
        n = len(configuracion.games_settings())
    except Exception:
        n = 0
    checks.append(_check("ok" if n else "warn", "Juegos encontrados",
                         f"{n} juegos de Steam, Xbox y Epic." if n else "No encontré juegos. Puedes buscar de nuevo en la pestaña Ajustes del panel."))

    rm = remote_info()
    if rm.get("ip"):
        remote = (f'<p>Tailscale está activo en esta PC. Desde tu iPad, con Tailscale encendido, abre '
                  f'<b>{html.escape(rm["url"])}</b> o escribe el código <b>{html.escape(rm.get("codigo") or "")}</b> en la página Conectar. '
                  f'Funciona desde cualquier lugar, sin abrir puertos de tu router.</p>')
    else:
        remote = ('<p>GameDeck nunca se abre a internet. Para usarlo lejos de casa instala <b>Tailscale</b> (gratis) en esta PC '
                  'y en tu iPad con la misma cuenta: crea una red privada cifrada solo entre tus dispositivos. '
                  'Cuando esté activo, aquí verás tu dirección y código para usar fuera de casa.</p>')
    with open(rutas.res("web", "bienvenida.html"), encoding="utf-8") as f:
        page = f.read()
    for k, v in {"{{VERSION}}": VERSION, "{{QR}}": qr, "{{URL}}": html.escape(url), "{{PIN}}": PIN, "{{CODE}}": code,
                 "{{CHECKS}}": "".join(checks), "{{REMOTO}}": remote, "{{DATA}}": html.escape(rutas.DATA)}.items():
        page = page.replace(k, v)
    return page.encode("utf-8")


# ------------------------------------------------------------ Biblioteca
_lib = {"t": 0, "data": None}


def library_info():
    """Por botón de juego: horas jugadas, última vez y si Steam lo está actualizando. Se calcula cada 20 s."""
    if _lib["data"] is not None and time.time() - _lib["t"] < 20:
        return _lib["data"]
    try:
        steam_time = biblioteca.steam_playtime()
    except Exception:
        steam_time = {}
    try:
        updates = biblioteca.steam_updates()
    except Exception:
        updates = {}
    own = supervision.load_stats()
    info = {}
    for bid, b in buttons()["byid"].items():
        if not b.get("carpeta") and not b.get("clave"):
            continue
        key = b.get("clave") or "boton:" + str(b.get("texto", ""))
        mine = own.get(key) or {}
        secs, last = mine.get("segundos", 0), mine.get("ultima", 0)
        if key.startswith("steam:"):
            st = steam_time.get(key[6:]) or {}
            secs = max(secs, st.get("minutos", 0) * 60)
            last = max(last, st.get("ultima", 0))
            up = updates.get(key[6:])
        else:
            up = None
        e = {}
        if secs:
            e["horas"] = round(secs / 3600, 1)
        if last:
            e["ultima"] = last
        if up:
            e.update(up)
        if e:
            info[bid] = e
    recientes = sorted((bid for bid in info if info[bid].get("ultima")), key=lambda b: -info[b]["ultima"])[:6]
    _lib.update(t=time.time(), data={"juegos": info, "recientes": recientes})
    return _lib["data"]


# ------------------------------------------------------------ Botones y acciones
CONFIG = configuracion.CONFIG
PIN_FILE = rutas.data("pin.txt")
_buttons = {"mtime": None, "groups": [], "byid": {}}


FIRST_RUN = not os.path.exists(PIN_FILE)


def load_pin():
    if os.path.exists(PIN_FILE):
        with open(PIN_FILE, encoding="utf-8") as f:
            pin = f.read().strip()
        if pin:
            return pin
    pin = f"{secrets.randbelow(10**6):06d}"
    with open(PIN_FILE, "w", encoding="utf-8") as f:
        f.write(pin)
    return pin


PIN = load_pin()


def buttons():
    """Lee botones.json; si lo editas, se recarga solo."""
    try:
        m = os.path.getmtime(CONFIG)
    except OSError:
        return _buttons
    if m != _buttons["mtime"]:
        try:
            with open(CONFIG, encoding="utf-8-sig") as f:
                cfg = json.load(f)
            groups, byid = [], {}
            for gi, g in enumerate(cfg.get("grupos", [])):
                items = []
                for bi, b in enumerate(g.get("botones", [])):
                    bid = f"{gi}-{bi}"
                    byid[bid] = b
                    items.append({"id": bid, "label": b.get("texto", "?"),
                                  "icon": b.get("icono", ""), "confirm": bool(b.get("confirmar")),
                                  "cover": bool(cover_sources(b)), "game": bool(b.get("carpeta")),
                                  "pos": re.sub(r"[^0-9a-z%. ]", "", str(b.get("portada_posicion", "")))[:20]})
                groups.append({"title": g.get("titulo", ""), "show": g.get("mostrar", ""),
                               "buttons": items})
            _buttons.update(mtime=m, groups=groups, byid=byid)
            print(f"[Botones] {len(byid)} botones cargados")
        except Exception as e:
            print(f"[Botones] Error en botones.json, sigo con la versión anterior: {e}")
            _buttons["mtime"] = m
    return _buttons


VK = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "tab": 0x09, "esc": 0x1B,
      "enter": 0x0D, "space": 0x20, "backspace": 0x08, "delete": 0x2E, "printscreen": 0x2C,
      "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "home": 0x24, "end": 0x23,
      "pageup": 0x21, "pagedown": 0x22, "insert": 0x2D,
      "vol_up": 0xAF, "vol_down": 0xAE, "mute": 0xAD,
      "media_next": 0xB0, "media_prev": 0xB1, "media_stop": 0xB2, "media_play": 0xB3}
VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})
# Nombres en español para el editor de botones
VK.update({"espacio": 0x20, "supr": 0x2E, "borrar": 0x08, "inicio": 0x24, "fin": 0x23, "arriba": 0x26,
           "abajo": 0x28, "izquierda": 0x25, "derecha": 0x27, "imprpant": 0x2C, "intro": 0x0D,
           "control": 0x11, "mayus": 0x10, "windows": 0x5B})
EXTENDED = {0x5B, 0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28,
            0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3}


def vk_code(key):
    k = str(key).lower()
    if k in VK:
        return VK[k]
    if len(k) == 1 and k.isalnum():
        return ord(k.upper())
    raise ValueError(f"tecla desconocida: {key}")


def press(keys):
    import ctypes

    user32 = ctypes.windll.user32
    codes = [vk_code(k) for k in keys]
    for c in codes:
        user32.keybd_event(c, 0, 1 if c in EXTENDED else 0, 0)
        time.sleep(0.02)
    for c in reversed(codes):
        user32.keybd_event(c, 0, (1 if c in EXTENDED else 0) | 2, 0)
        time.sleep(0.02)


# ------------------------------------------------------------------- Portadas
COVERS = rutas.data("portadas")
STEAM_ID = re.compile(r"^steam://(?:rungameid|run)/(\d+)")


def cover_sources(b):
    """Lista de lugares de donde sacar la portada de un botón."""
    p = b.get("portada")
    if p is False or p == "":
        return []
    if isinstance(p, str):
        if p.startswith(("http://", "https://")):
            return [p]
        return [os.path.join(COVERS, os.path.basename(p))]  # archivo en la carpeta portadas
    m = STEAM_ID.match(str(b.get("abrir", "")))
    if not m:
        return []
    a = m.group(1)
    return [f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{a}/library_600x900.jpg",
            f"https://cdn.cloudflare.steamstatic.com/steam/apps/{a}/library_600x900.jpg",
            f"https://cdn.cloudflare.steamstatic.com/steam/apps/{a}/header.jpg"]


def get_cover(b):
    """Devuelve (bytes, tipo). Descarga una sola vez y la guarda en portadas/cache."""
    for src in cover_sources(b):
        if not src.startswith("http"):
            if os.path.isfile(src):
                ext = os.path.splitext(src)[1].lower()
                with open(src, "rb") as f:
                    return f.read(), {".png": "image/png", ".webp": "image/webp"}.get(ext, "image/jpeg")
            continue
        cache = os.path.join(COVERS, "cache", hashlib.sha1(src.encode()).hexdigest()[:16] + ".jpg")
        if os.path.isfile(cache):
            with open(cache, "rb") as f:
                return f.read(), "image/jpeg"
        try:
            req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as r:
                data = r.read(5_000_000)
            if len(data) < 1000:
                continue
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            with open(cache, "wb") as f:
                f.write(data)
            return data, "image/jpeg"
        except Exception:
            continue
    return None, None


def run_action(b):
    if "pasos" in b:
        # Varios pasos seguidos (en segundo plano para no hacer esperar al panel)
        def seq(steps):
            for st in steps:
                try:
                    if "esperar" in st:
                        time.sleep(float(st["esperar"]))
                    else:
                        run_action(st)
                        time.sleep(0.15)
                except Exception as e:
                    print(f"[Pasos] {st}: {e}")
                    return
        threading.Thread(target=seq, args=(list(b["pasos"]),), daemon=True).start()
        return
    if "obs" in b:
        obs.do(b["obs"])
        return
    if "teclas" in b:
        juego.check_gamebar(b["teclas"])
        press(b["teclas"])
    elif "abrir" in b:
        # explorer.exe abre el enlace o programa SIN permisos de administrador
        subprocess.Popen(["explorer.exe", os.path.expandvars(b["abrir"])])
    elif "sistema" in b:
        s = b["sistema"]
        if s == "bloquear":
            import ctypes

            ctypes.windll.user32.LockWorkStation()
        elif s == "suspender":
            subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
        elif s == "apagar":
            subprocess.Popen(["shutdown", "/s", "/t", "5"])
        elif s == "mic_silenciar":
            conexiones.run(conexiones.mic_toggle)
        elif s == "mic_subir":
            conexiones.run(conexiones.mic_step, 10)
        elif s == "mic_bajar":
            conexiones.run(conexiones.mic_step, -10)
        else:
            raise ValueError(f"acción de sistema desconocida: {s}")
    else:
        raise ValueError("el botón no tiene ninguna acción")


WATCHER = juego.GameWatcher(buttons)


# ------------------------------------------------------------------- Seguridad
_fails = {}          # ip -> [intentos fallidos, bloqueado hasta]
_HOSTNAME = socket.gethostname().lower()


def client_allowed(ip):
    """Solo red local, la propia PC o VPN privada (Tailscale). Nunca internet."""
    try:
        return not ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def host_allowed(host):
    """Evita que una página web ajena use tu navegador para hablar con el servidor."""
    h = (host or "").strip().lower()
    if h.startswith("["):                      # IPv6: [::1]:8080
        h = h[1:h.find("]")]
    elif h.count(":") == 1:                    # quitar :8080
        h = h.split(":")[0]
    if h in ("localhost", _HOSTNAME, _HOSTNAME + ".local") or h.endswith(".ts.net"):
        return True
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


_global = {"hits": deque(), "until": 0.0}   # intentos fallidos de toda la red
GLOBAL_MAX, GLOBAL_WINDOW, GLOBAL_LOCK = 30, 900, 900


def _is_loopback(ip):
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def check_pin(ip, pin):
    """None si está bien; si no, (código, mensaje).
    Bloquea por dispositivo tras 5 fallos y, por si alguien cambia de IP para adivinar,
    también a toda la red tras 30 fallos en 15 min (la propia PC nunca se bloquea)."""
    now = time.time()
    count, until = _fails.get(ip, [0, 0])
    if until > now:
        return 429, f"Demasiados intentos. Espera {int(until - now) + 1} s."
    if _global["until"] > now and not _is_loopback(ip):
        return 429, f"Demasiados intentos con PIN equivocado en tu red. Espera {int(_global['until'] - now) + 1} s."
    if secrets.compare_digest(str(pin or ""), PIN):
        _fails.pop(ip, None)
        return None
    count += 1
    until = now + min(3600, 60 * 2 ** (count - 5)) if count >= 5 else 0
    _fails[ip] = [count, until]
    hits = _global["hits"]
    hits.append(now)
    while hits and hits[0] < now - GLOBAL_WINDOW:
        hits.popleft()
    if len(hits) >= GLOBAL_MAX:
        _global["until"] = now + GLOBAL_LOCK
        hits.clear()
        SECURITY_LOG.append({"t": now, "msg": "Muchos intentos con PIN equivocado desde tu red: bloqueado 15 min."})
        print("[Seguridad] Demasiados PIN equivocados en la red; bloqueo general 15 min")
    if count == 5:
        SECURITY_LOG.append({"t": now, "msg": f"5 intentos con PIN equivocado desde {ip}."})
    return 401, "PIN incorrecto"


SECURITY_LOG = deque(maxlen=20)   # avisos para Ajustes → Seguridad


def new_pin():
    """Genera un PIN nuevo; los dispositivos conectados tendrán que escribirlo otra vez."""
    global PIN
    pin = f"{secrets.randbelow(10**6):06d}"
    with open(PIN_FILE, "w", encoding="utf-8") as f:
        f.write(pin)
    PIN = pin
    _fails.clear()
    SECURITY_LOG.append({"t": time.time(), "msg": "PIN cambiado."})
    return pin


# ------------------------------------------------------------------- Servidor web
class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._safe_headers()
        self.end_headers()
        self.wfile.write(body)

    def _safe_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _guard(self):
        if not client_allowed(self.client_address[0]) or not host_allowed(self.headers.get("Host")):
            self.send(403, {"error": "solo se permite desde tu red local"})
            return False
        # Una página web ajena puede intentar mandar órdenes desde tu navegador: su Origin no coincide.
        origin = self.headers.get("Origin")
        if origin and origin != "null":
            o = origin.split("://", 1)[-1].rstrip("/").lower()
            if o != (self.headers.get("Host") or "").lower():
                self.send(403, {"error": "origen no permitido"})
                return False
        return True

    def _pin_header(self):
        """Para lecturas con datos personales (rutas de programas, dispositivos)."""
        bad = check_pin(self.client_address[0], self.headers.get("X-Pin"))
        if bad:
            self.send(bad[0], {"error": bad[1]})
            return False
        return True

    def do_GET(self):
        if not self._guard():
            return
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(rutas.res("web", "index.html"), "rb") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/bienvenida":
            # Muestra el PIN: solo desde la propia PC
            if not ipaddress.ip_address(self.client_address[0]).is_loopback:
                return self.send(403, {"error": "esta página solo se abre en la PC"})
            self.send(200, welcome_page(), "text/html; charset=utf-8")
        elif path == "/manifest.webmanifest":
            self.send(200, json.dumps({
                "name": "GameDeck", "short_name": "GameDeck", "lang": "es",
                "description": "El panel de tu PC gamer: FPS, temperaturas y controles.",
                "start_url": "/", "scope": "/", "display": "standalone", "orientation": "any",
                "background_color": "#07090c", "theme_color": "#07090c",
                "icons": [{"src": "icon.png", "sizes": "180x180", "type": "image/png"},
                          {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}).encode(),
                "application/manifest+json")
        elif path == "/icon-512.png":
            with open(rutas.res("web", "icon-512.png"), "rb") as f:
                self.send(200, f.read(), "image/png")
        elif path == "/icon.png":
            with open(rutas.res("web", "icon.png"), "rb") as f:
                self.send(200, f.read(), "image/png")
        elif path == "/api/config":
            self.send(200, {"games": configuracion.games_settings(), "version": VERSION})
        elif path == "/api/stats":
            g = WATCHER.current
            up = actualizar.state
            self.send(200, dict(STATE, cfg=buttons()["mtime"], game=dict(g, clave=game_key(g)) if g else None,
                                version=VERSION, update=up["ultima"] if up["estado"] in ("disponible", "descargando", "instalando") else None,
                                **SUP.live()))
        elif path == "/api/buttons":
            b = buttons()
            self.send(200, {"version": b["mtime"], "groups": b["groups"]})
        elif path.startswith("/portada/"):
            b = buttons()["byid"].get(path.rsplit("/", 1)[-1])
            data, ctype = get_cover(b) if b else (None, None)
            if data:
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "max-age=86400")
                self._safe_headers()
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send(404, {"error": "sin portada"})
        elif path == "/api/hw":
            self.send(200, componentes.snapshot())
        elif path == "/api/supervision":
            self.send(200, SUP.report())
        elif path == "/api/recomendar":
            if self._pin_header():
                clave = urllib.parse.parse_qs(self.path.split("?", 1)[-1]).get("clave", [""])[0]
                self.send(200, perfiles.recommend(clave, supervision.history()))
        elif path == "/api/remoto":
            if self._pin_header():
                self.send(200, remote_info())
        elif path == "/api/media":
            if self._pin_header():
                self.send(200, medios.now_playing())
        elif path == "/api/obs":
            if self._pin_header():
                c = obs.config()
                self.send(200, dict(obs.status(), puerto=c["puerto"], tiene_clave=bool(c["clave"])))
        elif path == "/api/historial":
            self.send(200, {"partidas": supervision.history()})
        elif path == "/api/actualizacion":
            self.send(200, dict(actualizar.state, actual=VERSION, auto=actualizar.auto_enabled(),
                                instalado=actualizar.installed()))
        elif path == "/api/biblioteca":
            self.send(200, library_info())
        elif path == "/api/editor":
            if self._pin_header():
                self.send(200, configuracion.editor_view())
        elif path == "/api/seguridad":
            if self._pin_header():
                self.send(200, {"avisos": list(SECURITY_LOG), "bloqueados": sum(1 for c, u in _fails.values() if u > time.time())})
        elif path == "/api/perfiles":
            if not self._pin_header():
                return
            self.send(200, {"perfiles": perfiles.all_profiles(), "opciones": perfiles.options(),
                            "juegos": [{"clave": game_key({"id": bid}), "texto": b.get("texto")}
                                       for bid, b in buttons()["byid"].items() if b.get("carpeta") or b.get("clave")]})
        elif path == "/api/devices":
            if self._pin_header():
                self.send(200, conexiones.snapshot())
        else:
            self.send(404, {"error": "no encontrado"})

    def do_POST(self):
        if not self._guard():
            return
        path = self.path.split("?")[0]
        if path not in ("/api/action", "/api/conn", "/api/game", "/api/hw", "/api/restart", "/api/config",
                        "/api/supervision", "/api/perfil", "/api/actualizacion", "/api/media"):
            return self.send(404, {"error": "no encontrado"})
        # Solo JSON: así un formulario de otra página no puede mandar órdenes sin que el navegador lo frene.
        if "application/json" not in (self.headers.get("Content-Type") or "").lower():
            return self.send(415, {"error": "petición inválida"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(min(n, 8192)) or b"{}")
        except Exception:
            return self.send(400, {"error": "petición inválida"})
        bad = check_pin(self.client_address[0], data.get("pin"))
        if bad:
            return self.send(bad[0], {"error": bad[1]})
        if path == "/api/restart":
            ok = arranque.restart()
            return self.send(200 if ok else 500, {"ok": ok} if ok else {"error": "no encontré el inicio automático"})
        if path == "/api/config":
            try:
                op = data.get("op")
                if op == "rescan":
                    configuracion.rescan()
                elif op == "obs_config":
                    obs.set_config(data.get("puerto"), data.get("clave"))
                elif op == "pin_nuevo":
                    return self.send(200, {"ok": True, "pin": new_pin()})
                elif op == "visible":
                    configuracion.set_visible(str(data.get("clave")), bool(data.get("visible")))
                elif op and (op.startswith("btn_") or op.startswith("group_")):
                    configuracion.edit(op, data, vk_code)
                else:
                    raise ValueError("operación desconocida")
            except Exception as e:
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/supervision":
            try:
                if data.get("op") == "alertas":
                    supervision.set_alert_config(data)
                elif data.get("op") == "borrar":
                    SUP.clear()
                elif data.get("op") == "borrar_historial":
                    supervision.clear_history(data.get("clave") or None)
                else:
                    raise ValueError("operación desconocida")
            except Exception as e:
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/actualizacion":
            try:
                op = data.get("op")
                if op == "buscar":
                    actualizar.check(VERSION)
                elif op == "instalar":
                    actualizar.install(restart_into)
                elif op == "auto":
                    actualizar.set_auto(bool(data.get("on")))
                else:
                    raise ValueError("operación desconocida")
            except Exception as e:
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/perfil":
            try:
                p = perfiles.save(str(data.get("clave") or ""), data.get("perfil") or {})
            except Exception as e:
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True, "perfil": p})
        if path == "/api/hw":
            try:
                componentes.do(data)
            except Exception as e:
                print(f"[Componentes] {data.get('op')}: {e}")
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/game":
            try:
                WATCHER.do(str(data.get("op")))
            except Exception as e:
                print(f"[Juego] {data.get('op')}: {e}")
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/media":
            try:
                medios.control(str(data.get("op")), press)
            except Exception as e:
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        if path == "/api/conn":
            try:
                conexiones.do(str(data.get("op")), data)
            except Exception as e:
                print(f"[Conexiones] {data.get('op')}: {e}")
                return self.send(500, {"error": str(e)})
            return self.send(200, {"ok": True})
        b = buttons()["byid"].get(str(data.get("id")))
        if b is None:
            return self.send(404, {"error": "ese botón ya no existe"})
        try:
            run_action(b)
        except Exception as e:
            print(f"[Acción] {b.get('texto')}: {e}")
            return self.send(500, {"error": str(e)})
        self.send(200, {"ok": True})

    def log_message(self, *args):
        pass


FPS = None


def restart_into(cmd):
    """Abre la versión nueva y cierra esta copia (dejando los ventiladores en automático)."""
    try:
        componentes.reset_all()
    except Exception:
        pass
    if FPS:
        FPS.stop()
    subprocess.Popen(cmd, cwd=rutas.APP, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    threading.Timer(1.0, os._exit, args=(0,)).start()


def serve():
    """El puerto puede tardar un momento en liberarse cuando la copia anterior se acaba de cerrar."""
    for _ in range(30):
        try:
            return ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
        except OSError:
            time.sleep(0.5)
    return ThreadingHTTPServer(("0.0.0.0", PORT), Handler)


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    if "--autoprueba" in sys.argv:
        # La usa la compilación en GitHub: confirma que el .exe trae todo lo que necesita
        ok = {"medios (lo que suena)": medios.AVAILABLE, "pycaw (audio)": bool(conexiones),
              "qrcode": bool(qrcode_ok()), "obs": hasattr(obs, "do"), "remoto": hasattr(remoto, "info")}
        for k, v in ok.items():
            print(f"{'OK ' if v else 'FALTA'} {k}")
        os._exit(0 if all(ok.values()) else 3)
    if "--desinstalar" in sys.argv:
        arranque.uninstall()
        sys.exit(0)
    if "--detener" in sys.argv:
        arranque.stop()
        sys.exit(0)
    arranque.prepare(PORT)
    actualizar.cleanup()
    threading.Timer(20, actualizar.cleanup).start()   # el .exe viejo sigue abierto unos segundos tras actualizar
    actualizar.state["actual"] = VERSION
    actualizar.start_auto(VERSION)
    configuracion.ensure()
    threading.Thread(target=arranque.startup_task, daemon=True).start()
    fps = FPS = FpsReader()
    fps.start()
    WATCHER.start()
    threading.Timer(15, perfiles.restore_leftover, args=(lambda: WATCHER.current is not None,)).start()
    threading.Thread(target=sampler, args=(fps,), daemon=True).start()
    print("=" * 52)
    print(f"  GameDeck {VERSION}")
    print(f"  Abre en el iPad:  http://{local_ip()}:{PORT}/?pin={PIN}")
    print(f"  PIN para los botones: {PIN}   (está en pin.txt)")
    try:
        print(f"  Código de conexión: {codigo.encode(local_ip(), PIN)}   (escríbelo en claudiocodea.github.io/GameDeck/conectar)")
    except ValueError:
        pass
    print("  Minimiza esta ventana; si la cierras, el panel se desconecta.")
    if not is_admin():
        print("  OJO: sin permisos de administrador no habrá FPS.")
    print("=" * 52)
    print(f"  En esta PC: http://localhost:{PORT}/bienvenida  (código QR y revisión)")
    if FIRST_RUN or "--bienvenida" in sys.argv:
        threading.Timer(4, arranque.open_url, args=(f"http://localhost:{PORT}/bienvenida",)).start()
    serve().serve_forever()
