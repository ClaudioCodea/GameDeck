import pytest
import codigo


@pytest.mark.parametrize("ip", ["192.168.0.23", "192.168.1.250", "10.0.0.5", "172.16.4.9", "100.101.5.7", "10.200.30.40"])
@pytest.mark.parametrize("pin", ["000000", "039522", "999999"])
def test_ida_y_vuelta(ip, pin):
    code = codigo.encode(ip, pin)
    assert codigo.decode(code) == (ip, pin)


def test_tolera_minusculas_y_espacios():
    code = codigo.encode("192.168.0.23", "123456")
    assert codigo.decode(code.lower().replace("-", " ")) == codigo.decode(code)


def test_detecta_error_de_dedo():
    code = codigo.encode("192.168.0.23", "123456").replace("-", "")
    wrong = ("1" if code[3] != "1" else "2").join([code[:3], code[4:]])
    with pytest.raises(ValueError):
        codigo.decode(wrong)
