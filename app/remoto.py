"""Acceso fuera de casa con Tailscale (red privada gratuita entre tus dispositivos).

GameDeck nunca se abre a internet. Con Tailscale, tu iPad y tu PC quedan en una red privada
cifrada aunque estén lejos: la PC recibe una dirección 100.x.y.z que solo ven tus dispositivos.
Aquí solo se detecta esa dirección para mostrarla en la bienvenida y en Ajustes.
"""
import ipaddress
import json
import os
import shutil
import subprocess
import time

import psutil

TAILNET = ipaddress.ip_network("100.64.0.0/10")
_cache = {"t": 0.0, "data": None}


def _tailscale_exe():
    for p in (shutil.which("tailscale"),
              os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")):
        if p and os.path.exists(p):
            return p
    return None


def _tailnet_ip():
    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            try:
                ip = ipaddress.ip_address(a.address)
            except ValueError:
                continue
            if ip.version == 4 and ip in TAILNET:
                return str(ip), name
    return None, None


def info(max_age=30):
    """{"instalado", "ip", "nombre"} — se revisa como mucho cada 30 s."""
    if _cache["data"] and time.time() - _cache["t"] < max_age:
        return _cache["data"]
    exe = _tailscale_exe()
    ip, _ = _tailnet_ip()
    name = None
    if exe and ip:
        try:
            r = subprocess.run([exe, "status", "--json"], capture_output=True, timeout=4,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            name = (json.loads(r.stdout or b"{}").get("Self") or {}).get("DNSName", "").rstrip(".") or None
        except Exception:
            name = None
    data = {"instalado": bool(exe or ip), "ip": ip, "nombre": name}
    _cache.update(t=time.time(), data=data)
    return data
