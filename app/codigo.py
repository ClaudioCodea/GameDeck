"""Código de conexión: la dirección de la PC en la red + el PIN, escritos en pocas letras.

No hay servidor: la página "Conectar" de GameDeck decodifica el código en el navegador y
manda al panel de la PC (http://IP:8080/?pin=...). El mismo algoritmo está en docs/conectar.html.

Formato (bits, de izquierda a derecha):
  tipo (2) | dirección | PIN (20) | verificación (4)
  tipo 0 = 192.168.a.b  -> 16 bits   (9 caracteres)
  tipo 1 = 10.a.b.c     -> 24 bits   (10 caracteres)
  tipo 2 = 172.16-31.x.y -> 20 bits  (10 caracteres)
  tipo 3 = cualquier IPv4 -> 32 bits (12 caracteres)
Se escribe en base 32 de Crockford (sin I, L, O, U para no confundir).
"""

ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_ADDR_BITS = {0: 16, 1: 24, 2: 20, 3: 32}


def _bits(value, n):
    return [(value >> (n - 1 - i)) & 1 for i in range(n)]


def _num(bits):
    v = 0
    for b in bits:
        v = (v << 1) | b
    return v


def _check(bits):
    """4 bits de verificación: suma ponderada de grupos de 4 bits."""
    padded = bits + [0] * (-len(bits) % 4)
    total = 0
    for i in range(0, len(padded), 4):
        total += (i // 4 + 1) * _num(padded[i:i + 4])
    return total % 16


def encode(ip, pin):
    o = [int(x) for x in ip.split(".")]
    if len(o) != 4 or not all(0 <= x <= 255 for x in o):
        raise ValueError("dirección IPv4 inválida")
    pin = int(pin)
    if not 0 <= pin <= 999999:
        raise ValueError("PIN inválido")
    if o[0] == 192 and o[1] == 168:
        kind, addr = 0, (o[2] << 8) | o[3]
    elif o[0] == 10:
        kind, addr = 1, (o[1] << 16) | (o[2] << 8) | o[3]
    elif o[0] == 172 and 16 <= o[1] <= 31:
        kind, addr = 2, ((o[1] - 16) << 16) | (o[2] << 8) | o[3]
    else:
        kind, addr = 3, (o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]
    bits = _bits(kind, 2) + _bits(addr, _ADDR_BITS[kind]) + _bits(pin, 20)
    bits += _bits(_check(bits), 4)
    bits += [0] * (-len(bits) % 5)
    chars = "".join(ALPHABET[_num(bits[i:i + 5])] for i in range(0, len(bits), 5))
    return "-".join(chars[i:i + 3] if len(chars) <= 9 else chars[i:i + 4]
                    for i in range(0, len(chars), 3 if len(chars) <= 9 else 4))


def decode(code):
    clean = code.upper().replace("-", "").replace(" ", "")
    clean = clean.replace("O", "0").replace("I", "1").replace("L", "1")
    bits = []
    for ch in clean:
        if ch not in ALPHABET:
            raise ValueError("carácter inválido")
        bits += _bits(ALPHABET.index(ch), 5)
    if len(bits) < 2:
        raise ValueError("código incompleto")
    kind = _num(bits[:2])
    n = 2 + _ADDR_BITS[kind] + 20
    if len(bits) < n + 4 or len(clean) != -(-(n + 4) // 5):
        raise ValueError("código incompleto")
    if _check(bits[:n]) != _num(bits[n:n + 4]):
        raise ValueError("código mal escrito")
    addr = _num(bits[2:2 + _ADDR_BITS[kind]])
    pin = _num(bits[2 + _ADDR_BITS[kind]:n])
    if kind == 0:
        ip = f"192.168.{addr >> 8}.{addr & 255}"
    elif kind == 1:
        ip = f"10.{addr >> 16}.{(addr >> 8) & 255}.{addr & 255}"
    elif kind == 2:
        ip = f"172.{16 + (addr >> 16)}.{(addr >> 8) & 255}.{addr & 255}"
    else:
        ip = f"{addr >> 24}.{(addr >> 16) & 255}.{(addr >> 8) & 255}.{addr & 255}"
    return ip, f"{pin:06d}"
