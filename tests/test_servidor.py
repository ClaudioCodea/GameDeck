"""El servidor de verdad (con los módulos de Windows simulados): PIN en las lecturas,
peticiones malformadas y alguien intentando saturar el puerto."""
import http.client
import socket
import sys
import threading
import time
import types
from unittest import mock

import pytest


class _Cualquiera(types.ModuleType):
    def __getattr__(self, k):
        if k.startswith("__"):
            raise AttributeError(k)
        return lambda *a, **kw: {}


@pytest.fixture(scope="module")
def srv():
    falsos = {n: _Cualquiera(n) for n in ("componentes", "conexiones", "biblioteca", "lhm", "medios",
                                           "juego", "arranque", "remoto")}
    falsos["juego"].GameWatcher = type("GW", (), {"current": None, "__init__": lambda s, *a: None})
    with mock.patch.dict(sys.modules, falsos), mock.patch.object(sys, "argv", ["server.py"]):
        sys.modules.pop("server", None)
        import server
        import seguridad
        s = server.Server(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        yield s.server_address[1], seguridad
        s.shutdown()
        sys.modules.pop("server", None)


def _req(port, metodo, ruta, body=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(metodo, ruta, body=body, headers={"Host": f"127.0.0.1:{port}", **(headers or {})})
    r = c.getresponse()
    r.read()
    return r.status


def test_lecturas_piden_pin(srv):
    port, seg = srv
    seg.reset()
    for ruta in ("/api/stats", "/api/buttons", "/api/biblioteca", "/api/hw", "/api/config"):
        assert _req(port, "GET", ruta) == 401, ruta
    seg.reset()
    assert _req(port, "GET", "/api/buttons", headers={"X-Pin": seg.PIN}) == 200
    assert _req(port, "GET", "/") == 200                     # la página sí, para poder escribir el PIN


def test_peticiones_malformadas(srv):
    port, _ = srv
    js = {"Content-Type": "application/json"}
    assert _req(port, "POST", "/api/action", b"", {**js, "Content-Length": "-1"}) == 413
    assert _req(port, "POST", "/api/action", b"", {**js, "Content-Length": "99999"}) == 413
    assert _req(port, "POST", "/api/action", b"[1]", js) == 400


def test_saturar_el_puerto_no_lo_tumba(srv):
    port, _ = srv
    colgadas = [socket.create_connection(("127.0.0.1", port)) for _ in range(80)]
    time.sleep(0.3)
    for s in colgadas:
        s.close()
    time.sleep(0.5)
    assert _req(port, "GET", "/") == 200                     # al soltarlas, responde normal
