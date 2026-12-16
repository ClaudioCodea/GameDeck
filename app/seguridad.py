"""PIN y reglas de acceso de GameDeck (sin nada de Windows, para poder probarlo en GitHub).

- Solo responde a la red local, la propia PC o una VPN privada como Tailscale; nunca a internet.
- Rechaza nombres de dominio ajenos en el encabezado Host (ataques de "DNS rebinding") y
  órdenes que vengan de otra página web (encabezado Origin distinto).
- PIN de 6 dígitos con bloqueo por dispositivo y, por si alguien cambia de IP para adivinar,
  también de toda la red. La propia PC y tus dispositivos ya conocidos no caen en el bloqueo
  general (así nadie en tu wifi puede dejarte fuera a propósito).
- Registro de actividad en actividad.log (carpeta de datos): PIN equivocados, dispositivos
  nuevos, botones usados y cambios de configuración. Sobrevive a los reinicios.
"""
import ipaddress
import json
import os
import secrets
import socket
import threading
import time
from collections import deque

import rutas

PIN_FILE = rutas.data("pin.txt")
LOG_FILE = rutas.data("actividad.log")
KNOWN_FILE = rutas.data("dispositivos.json")
FIRST_RUN = not os.path.exists(PIN_FILE)
LOG_MAX = 1_000_000                                # al pasar ~1 MB se guarda como actividad.log.1
KNOWN_DAYS = 30                                    # un dispositivo es "conocido" si entró en los últimos 30 días

MAX_TRIES = 5                                      # por dispositivo, antes de esperar
GLOBAL_MAX, GLOBAL_WINDOW, GLOBAL_LOCK = 30, 900, 900

_fails = {}                                        # ip -> [intentos fallidos, bloqueado hasta]
_global = {"hits": deque(), "until": 0.0}          # intentos fallidos de toda la red
SECURITY_LOG = deque(maxlen=20)                    # avisos para Ajustes → Seguridad
_HOSTNAME = socket.gethostname().lower()
_lock = threading.Lock()


# ------------------------------------------------------------------- Registro de actividad
def log(msg, ip="", aviso=False, now=None):
    """Agrega una línea a actividad.log: fecha, tipo, IP y qué pasó. Nunca escribe el PIN.
    aviso=True además lo muestra en Ajustes → Seguridad."""
    now = time.time() if now is None else now
    msg = " ".join(str(msg).split())[:300]
    if aviso:
        SECURITY_LOG.append({"t": now, "msg": msg})
    line = "\t".join((time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
                      "AVISO" if aviso else "info", ip or "-", msg)) + "\n"
    with _lock:
        try:
            if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > LOG_MAX:
                os.replace(LOG_FILE, LOG_FILE + ".1")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass


def _load_avisos():
    """Al arrancar: recupera los últimos avisos del registro para que no se pierdan al reiniciar."""
    try:
        with open(LOG_FILE, encoding="utf-8") as f:
            lines = deque(f, maxlen=2000)
    except OSError:
        return
    for line in lines:
        parts = line.rstrip("\n").split("\t")
        if len(parts) == 4 and parts[1] == "AVISO":
            try:
                t = time.mktime(time.strptime(parts[0], "%Y-%m-%d %H:%M:%S"))
            except ValueError:
                continue
            SECURITY_LOG.append({"t": t, "msg": parts[3]})


# ------------------------------------------------------------------- Dispositivos conocidos
def _load_known():
    try:
        with open(KNOWN_FILE, encoding="utf-8") as f:
            d = json.load(f)
        return {str(k): float(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


_known = _load_known()                             # ip -> última vez que entró con el PIN correcto


def _save_known():
    try:
        with open(KNOWN_FILE, "w", encoding="utf-8") as f:
            json.dump(_known, f)
    except OSError:
        pass


def _is_known(ip, now):
    return now - _known.get(ip, -1e12) < KNOWN_DAYS * 86400


def _remember(ip, now):
    """Anota el dispositivo; avisa si es la primera vez que entra (o hacía mucho que no)."""
    if _is_loopback(ip):
        return
    last = _known.get(ip)
    if last is None or now - last > KNOWN_DAYS * 86400:
        log(f"Dispositivo nuevo entró con el PIN: {ip}. Si no fuiste tú, cambia el PIN.", ip, aviso=True, now=now)
    elif now - last < 3600:
        return                                     # no reescribir el archivo en cada petición
    _known[ip] = now
    _save_known()


def _random_pin():
    return f"{secrets.randbelow(10**6):06d}"


def load_pin():
    if os.path.exists(PIN_FILE):
        with open(PIN_FILE, encoding="utf-8") as f:
            pin = f.read().strip()
        if pin:
            return pin
    pin = _random_pin()
    with open(PIN_FILE, "w", encoding="utf-8") as f:
        f.write(pin)
    return pin


PIN = load_pin()
_load_avisos()


def client_allowed(ip):
    """Solo red local, la propia PC o VPN privada (Tailscale). Nunca internet."""
    try:
        return not ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def host_allowed(host):
    """Evita que una página web ajena use tu navegador para hablar con GameDeck."""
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


def origin_allowed(origin, host):
    """Una orden con Origin de otro sitio (otra página abierta en tu navegador) se rechaza."""
    if not origin or origin == "null":
        return True
    return origin.split("://", 1)[-1].rstrip("/").lower() == (host or "").lower()


def _is_loopback(ip):
    try:
        return ipaddress.ip_address(ip).is_loopback
    except ValueError:
        return False


def check_pin(ip, pin, now=None):
    """None si está bien; si no, (código, mensaje)."""
    if not pin:
        # Sin PIN nadie está adivinando: es un panel que se quedó abierto desde una versión anterior y
        # pregunta cada segundo. Se rechaza, pero no cuenta como intento (bloquearía el iPad del dueño).
        return 401, "Falta el PIN"
    now = time.time() if now is None else now
    count, until = _fails.get(ip, [0, 0])
    if until > now:
        return 429, f"Demasiados intentos. Espera {int(until - now) + 1} s."
    if _global["until"] > now and not _is_loopback(ip) and not _is_known(ip, now):
        return 429, f"Demasiados intentos con PIN equivocado en tu red. Espera {int(_global['until'] - now) + 1} s."
    if secrets.compare_digest(str(pin or ""), PIN):
        _fails.pop(ip, None)
        _remember(ip, now)
        return None
    count += 1
    until = now + min(3600, 60 * 2 ** (count - MAX_TRIES)) if count >= MAX_TRIES else 0
    _fails[ip] = [count, until]
    log(f"PIN equivocado (intento {count})", ip, now=now)
    hits = _global["hits"]
    hits.append(now)
    while hits and hits[0] < now - GLOBAL_WINDOW:
        hits.popleft()
    if len(hits) >= GLOBAL_MAX:
        _global["until"] = now + GLOBAL_LOCK
        hits.clear()
        log("Muchos intentos con PIN equivocado desde tu red: bloqueado 15 min (tus dispositivos conocidos siguen entrando).",
            ip, aviso=True, now=now)
        print("[Seguridad] Demasiados PIN equivocados en la red; bloqueo general 15 min")
    if count == MAX_TRIES:
        log(f"{MAX_TRIES} intentos con PIN equivocado desde {ip}.", ip, aviso=True, now=now)
    return 401, "PIN incorrecto"


def blocked_count(now=None):
    now = time.time() if now is None else now
    return sum(1 for c, u in _fails.values() if u > now)


def new_pin():
    """Genera un PIN nuevo; los dispositivos conectados tendrán que escribirlo otra vez."""
    global PIN
    pin = _random_pin()
    with open(PIN_FILE, "w", encoding="utf-8") as f:
        f.write(pin)
    PIN = pin
    _fails.clear()
    _known.clear()                                 # quien tenía el PIN viejo ya no es "conocido"
    _save_known()
    log("PIN cambiado.", aviso=True)
    return pin


def reset():
    """Solo para las pruebas automáticas."""
    _fails.clear()
    _global["hits"].clear()
    _global["until"] = 0.0
    SECURITY_LOG.clear()
    _known.clear()
    for f in (LOG_FILE, LOG_FILE + ".1", KNOWN_FILE):
        try:
            os.remove(f)
        except OSError:
            pass
