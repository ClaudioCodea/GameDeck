import pytest
import os
import seguridad as s


@pytest.fixture(autouse=True)
def limpio():
    s.reset()
    s.PIN = "123456"
    yield
    s.reset()


def test_pin_correcto_y_equivocado():
    assert s.check_pin("192.168.0.10", "123456") is None
    assert s.check_pin("192.168.0.10", "000000")[0] == 401
    assert s.check_pin("192.168.0.10", None)[0] == 401


def test_panel_viejo_sin_pin_no_bloquea():
    # Al actualizar, el panel que quedó abierto en el iPad pide datos cada segundo sin mandar el PIN
    for i in range(s.GLOBAL_MAX + 5):
        assert s.check_pin("192.168.0.10", None if i % 2 else "", now=1000 + i)[0] == 401
    assert s.check_pin("192.168.0.10", "123456", now=1040) is None
    assert s._global["until"] == 0.0 and not any("intentos" in a["msg"] for a in s.SECURITY_LOG)


def test_bloqueo_por_dispositivo_tras_5_fallos():
    for _ in range(5):
        s.check_pin("192.168.0.10", "000000", now=1000)
    code, msg = s.check_pin("192.168.0.10", "123456", now=1001)   # ni con el PIN correcto
    assert code == 429
    assert s.check_pin("192.168.0.11", "123456", now=1001) is None  # otro dispositivo sí entra
    assert s.check_pin("192.168.0.10", "123456", now=1000 + 61) is None   # pasado el minuto, sí


def test_bloqueo_general_si_cambian_de_ip():
    for i in range(s.GLOBAL_MAX):
        s.check_pin(f"192.168.1.{i}", "000000", now=2000 + i)
    assert s.check_pin("192.168.2.200", "123456", now=2100)[0] == 429
    assert s.check_pin("127.0.0.1", "123456", now=2100) is None            # la propia PC nunca
    assert s.check_pin("192.168.2.200", "123456", now=2100 + s.GLOBAL_LOCK + 1) is None
    assert any("bloqueado" in a["msg"] for a in s.SECURITY_LOG)


def test_solo_red_local():
    for ip in ("192.168.0.5", "10.1.2.3", "172.20.0.1", "127.0.0.1", "100.100.1.1", "fe80::1", "::1"):
        assert s.client_allowed(ip), ip
    for ip in ("8.8.8.8", "1.1.1.1", "2001:4860:4860::8888", "basura"):
        assert not s.client_allowed(ip), ip


def test_host_contra_dns_rebinding():
    for h in ("192.168.0.23:8080", "localhost:8080", "[::1]:8080", "mipc.tail1234.ts.net:8080", s._HOSTNAME + ":8080"):
        assert s.host_allowed(h), h
    for h in ("evil.com", "evil.com:8080", "192.168.0.23.nip.io:8080", "", None):
        assert not s.host_allowed(h), h


def test_origen_de_otra_pagina():
    assert s.origin_allowed(None, "192.168.0.23:8080")
    assert s.origin_allowed("http://192.168.0.23:8080", "192.168.0.23:8080")
    assert not s.origin_allowed("https://evil.com", "192.168.0.23:8080")
    assert not s.origin_allowed("http://192.168.0.23:9999", "192.168.0.23:8080")


def test_cambiar_pin():
    s.check_pin("192.168.0.10", "000000")
    nuevo = s.new_pin()
    assert len(nuevo) == 6 and nuevo.isdigit()
    assert open(s.PIN_FILE).read() == nuevo
    assert s.check_pin("192.168.0.10", nuevo) is None


def test_registro_de_actividad_sin_el_pin():
    s.check_pin("192.168.0.10", "000000", now=3000)
    s.log("Botón: Discord", "192.168.0.10")
    texto = open(s.LOG_FILE, encoding="utf-8").read()
    assert "PIN equivocado" in texto and "Botón: Discord" in texto and "192.168.0.10" in texto
    assert "000000" not in texto and "123456" not in texto      # nunca se escribe un PIN


def test_avisos_sobreviven_al_reinicio():
    s.log("5 intentos con PIN equivocado desde 192.168.0.66.", "192.168.0.66", aviso=True)
    s.log("algo normal")
    s.SECURITY_LOG.clear()
    s._load_avisos()                                              # lo que hace al arrancar
    assert [a["msg"] for a in s.SECURITY_LOG] == ["5 intentos con PIN equivocado desde 192.168.0.66."]


def test_registro_rota_al_crecer(monkeypatch):
    monkeypatch.setattr(s, "LOG_MAX", 200)
    for i in range(20):
        s.log(f"línea {i}")
    assert os.path.exists(s.LOG_FILE + ".1")
    assert os.path.getsize(s.LOG_FILE) < 400


def test_dispositivo_nuevo_avisa_una_vez():
    assert s.check_pin("192.168.0.20", "123456", now=4000) is None
    assert s.check_pin("192.168.0.20", "123456", now=4010) is None
    nuevos = [a for a in s.SECURITY_LOG if "Dispositivo nuevo" in a["msg"]]
    assert len(nuevos) == 1
    assert s.check_pin("127.0.0.1", "123456", now=4020) is None   # la propia PC no avisa
    assert len([a for a in s.SECURITY_LOG if "Dispositivo nuevo" in a["msg"]]) == 1


def test_bloqueo_general_no_deja_fuera_a_tu_ipad():
    assert s.check_pin("192.168.0.20", "123456", now=5000) is None          # tu iPad ya entró antes
    for i in range(s.GLOBAL_MAX):                                           # alguien en tu wifi falla a propósito
        s.check_pin(f"192.168.1.{i}", "000000", now=5001 + i)
    assert s.check_pin("192.168.0.20", "123456", now=5100) is None          # tu iPad sigue entrando
    assert s.check_pin("192.168.2.200", "123456", now=5100)[0] == 429       # uno desconocido no


def test_cambiar_pin_olvida_dispositivos():
    s.check_pin("192.168.0.20", "123456", now=6000)
    s.new_pin()
    assert not s._is_known("192.168.0.20", 6001)
