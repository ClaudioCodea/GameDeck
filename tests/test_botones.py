import pytest
import configuracion as c

TECLAS = {"ctrl", "shift", "alt", "m", "f9", "win", "c"}


def vk(k):
    if k not in TECLAS:
        raise ValueError(f"tecla desconocida: {k}")
    return 1


def test_pasos_validos():
    pasos = c.parse_steps("abrir: discord://\nesperar: 2,5\nteclas: ctrl+shift+m\nsistema: mic_silenciar", vk)
    assert pasos == [{"abrir": "discord://"}, {"esperar": 2.5}, {"teclas": ["ctrl", "shift", "m"]}, {"sistema": "mic_silenciar"}]
    assert c.parse_steps(c.steps_text(pasos), vk) == pasos           # ida y vuelta con el editor


@pytest.mark.parametrize("texto, error", [
    ("", "al menos un paso"),
    ("hola", "empieza con"),
    ("teclas: ctrl+tecla_rara", "desconocida"),
    ("sistema: apagar", "no válida"),              # apagar o suspender nunca en pasos
    ("esperar: mucho", "segundos"),
    ("obs: grabar", "no se reconoce"),             # OBS se quitó
    ("\n".join(["esperar: 1"] * 11), "máximo"),
])
def test_pasos_invalidos(texto, error):
    with pytest.raises(ValueError, match=error):
        c.parse_steps(texto, vk)


def test_esperar_tiene_limites():
    assert c.parse_steps("esperar: 999", vk) == [{"esperar": 30.0}]
    assert c.parse_steps("esperar: 0", vk) == [{"esperar": 0.1}]


def test_boton_apagar_siempre_confirma():
    b = c._check_button({"texto": "Apagar", "icono": "power", "tipo": "sistema", "valor": "apagar"}, vk, False)
    assert b["confirmar"] is True


def test_boton_sin_nombre_o_accion():
    with pytest.raises(ValueError):
        c._check_button({"texto": "", "tipo": "abrir", "valor": "x"}, vk, False)
    with pytest.raises(ValueError):
        c._check_button({"texto": "X", "tipo": "otro", "valor": "x"}, vk, False)
