import pytest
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
