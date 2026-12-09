"""PIN y reglas de acceso de GameDeck (sin nada de Windows, para poder probarlo en GitHub).

- Solo responde a la red local, la propia PC o una VPN privada como Tailscale; nunca a internet.
- Rechaza nombres de dominio ajenos en el encabezado Host (ataques de "DNS rebinding") y
  órdenes que vengan de otra página web (encabezado Origin distinto).
- PIN de 6 dígitos con bloqueo por dispositivo y, por si alguien cambia de IP para adivinar,
  también de toda la red. La propia PC nunca se bloquea.
"""
import ipaddress
import os
import secrets
import socket
import time
from collections import deque

import rutas

PIN_FILE = rutas.data("pin.txt")
FIRST_RUN = not os.path.exists(PIN_FILE)

MAX_TRIES = 5                                      # por dispositivo, antes de esperar
GLOBAL_MAX, GLOBAL_WINDOW, GLOBAL_LOCK = 30, 900, 900

_fails = {}                                        # ip -> [intentos fallidos, bloqueado hasta]
_global = {"hits": deque(), "until": 0.0}          # intentos fallidos de toda la red
SECURITY_LOG = deque(maxlen=20)                    # avisos para Ajustes → Seguridad
_HOSTNAME = socket.gethostname().lower()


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
    now = time.time() if now is None else now
    count, until = _fails.get(ip, [0, 0])
    if until > now:
        return 429, f"Demasiados intentos. Espera {int(until - now) + 1} s."
    if _global["until"] > now and not _is_loopback(ip):
        return 429, f"Demasiados intentos con PIN equivocado en tu red. Espera {int(_global['until'] - now) + 1} s."
    if secrets.compare_digest(str(pin or ""), PIN):
        _fails.pop(ip, None)
        return None
    count += 1
    until = now + min(3600, 60 * 2 ** (count - MAX_TRIES)) if count >= MAX_TRIES else 0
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
    if count == MAX_TRIES:
        SECURITY_LOG.append({"t": now, "msg": f"{MAX_TRIES} intentos con PIN equivocado desde {ip}."})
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
    SECURITY_LOG.append({"t": time.time(), "msg": "PIN cambiado."})
    return pin


def reset():
    """Solo para las pruebas automáticas."""
    _fails.clear()
    _global["hits"].clear()
    _global["until"] = 0.0
    SECURITY_LOG.clear()
