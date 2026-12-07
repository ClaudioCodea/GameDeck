"""Rutas del programa: funciona igual en desarrollo (python server.py) y empaquetado (.exe)."""
import os
import sys

FROZEN = getattr(sys, "frozen", False)
# Carpeta del programa: junto al .exe, o la carpeta de este archivo en desarrollo
APP = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
# Archivos incluidos dentro del paquete (página web, configuración base)
RES = getattr(sys, "_MEIPASS", APP)


def _data_dir():
    """Dónde guardar botones, PIN, portadas y registros.

    - Instalado (Archivos de programa): %APPDATA%\\GameDeck, que el usuario siempre puede escribir.
    - Portátil (.zip descomprimido, o una instalación vieja que ya tiene sus datos junto al
      .exe) y desarrollo: la misma carpeta del programa.
    """
    if not FROZEN:
        return APP
    if any(os.path.exists(os.path.join(APP, f)) for f in ("botones.json", "pin.txt", "portable.txt")):
        return APP
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, "GameDeck")
    os.makedirs(path, exist_ok=True)
    return path


DATA = _data_dir()


def app(*p):
    """Herramientas incluidas (PresentMon, LibreHardwareMonitor)."""
    return os.path.join(APP, *p)


def data(*p):
    """Datos del usuario (botones.json, pin.txt, portadas, componentes.json, registros)."""
    return os.path.join(DATA, *p)


def res(*p):
    """Recursos de solo lectura incluidos en el programa."""
    return os.path.join(RES, *p)
