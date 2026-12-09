"""Las pruebas corren en Linux (GitHub): se usan solo los módulos sin Windows y una carpeta
de datos temporal, para no tocar nada real."""
import os
import sys
import tempfile
import types

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
DATA = tempfile.mkdtemp(prefix="gamedeck-pruebas-")

rutas = types.ModuleType("rutas")
rutas.FROZEN = False
rutas.APP = rutas.RES = APP
rutas.DATA = DATA
rutas.app = lambda *p: os.path.join(APP, *p)
rutas.res = lambda *p: os.path.join(APP, *p)
rutas.data = lambda *p: os.path.join(DATA, *p)
sys.modules["rutas"] = rutas

# Módulos que dependen de Windows: versiones falsas y mínimas
for name in ("componentes", "conexiones", "biblioteca"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["componentes"].plans = lambda: [{"id": "bal", "name": "Equilibrado", "active": True},
                                            {"id": "hi", "name": "Alto rendimiento", "active": False}]
sys.modules["componentes"].fans = lambda: ([{"id": "/lpc/0/control/0", "locked": False}], {})
sys.modules["componentes"].gpu_power = lambda: {"min": 45, "max": 75, "default": 75, "limit": 75}

sys.path.insert(0, APP)
