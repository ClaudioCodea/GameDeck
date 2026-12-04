"""Rutas del programa: funciona igual en desarrollo (python server.py) y empaquetado (.exe)."""
import os
import sys

FROZEN = getattr(sys, "frozen", False)
# Carpeta del programa: junto al .exe, o la carpeta de este archivo en desarrollo
APP = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
# Archivos incluidos dentro del paquete (página web, configuración base)
RES = getattr(sys, "_MEIPASS", APP)


def app(*p):
    """Herramientas y datos del usuario (PresentMon, LibreHardwareMonitor, botones.json, pin.txt...)."""
    return os.path.join(APP, *p)


def res(*p):
    """Recursos de solo lectura incluidos en el programa."""
    return os.path.join(RES, *p)
