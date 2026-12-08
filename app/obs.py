"""Control de OBS Studio por obs-websocket v5 (viene incluido en OBS 28 o más nuevo).

En OBS: Herramientas → Ajustes del servidor WebSocket → Activar. Si pones contraseña,
escríbela en GameDeck (Ajustes → OBS). Solo se conecta a OBS en esta misma PC.
Cliente WebSocket mínimo con la biblioteca estándar: no hace falta instalar nada.
"""
import base64
import hashlib
import json
import os
import socket
import struct
import threading

import rutas

CFG = rutas.data("obs.json")
ACTIONS = {
    "grabar": ("ToggleRecord", "Grabar en OBS (iniciar/detener)"),
    "pausa": ("ToggleRecordPause", "Pausar grabación de OBS"),
    "transmitir": ("ToggleStream", "Transmitir en OBS (iniciar/detener)"),
    "repeticion": ("SaveReplayBuffer", "Guardar repetición de OBS"),
    "camara": ("ToggleVirtualCam", "Cámara virtual de OBS"),
}
_lock = threading.Lock()


def config():
    try:
        with open(CFG, encoding="utf-8-sig") as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    return {"puerto": int(c.get("puerto") or 4455), "clave": str(c.get("clave") or "")}


def set_config(puerto=None, clave=None):
    c = config()
    if puerto:
        c["puerto"] = max(1, min(65535, int(puerto)))
    if clave is not None:
        c["clave"] = str(clave)[:200]
    tmp = CFG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f)
    os.replace(tmp, CFG)


class _WS:
    """WebSocket de texto, sin extensiones, solo hacia 127.0.0.1."""

    def __init__(self, port, timeout=3):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
               f"Sec-WebSocket-Protocol: obswebsocket.json\r\n\r\n")
        self.s.sendall(req.encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.s.recv(1024)
            if not chunk:
                raise ConnectionError("OBS cerró la conexión")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("OBS no aceptó la conexión")
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise ConnectionError("OBS cerró la conexión")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        head = bytearray([0x81])
        n = len(data)
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.s.sendall(bytes(head) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        while True:
            b1, b2 = self._read(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            if op == 0x1:
                return json.loads(payload)
            if op == 0x8:
                raise ConnectionError("OBS cerró la conexión")
            # ping/pong u otros: se ignoran

    def close(self):
        try:
            self.s.sendall(bytes([0x88, 0x80]) + os.urandom(4))   # cierre ordenado
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass


def _session():
    c = config()
    try:
        ws = _WS(c["puerto"])
    except OSError:
        raise RuntimeError("OBS no responde. Ábrelo y activa el servidor WebSocket (Herramientas → Ajustes del servidor WebSocket).")
    hello = ws.recv()
    ident = {"rpcVersion": 1, "eventSubscriptions": 0}
    auth = (hello.get("d") or {}).get("authentication")
    if auth:
        if not c["clave"]:
            ws.close()
            raise RuntimeError("OBS pide contraseña: escríbela en GameDeck, Ajustes → OBS.")
        secret = base64.b64encode(hashlib.sha256((c["clave"] + auth["salt"]).encode()).digest()).decode()
        ident["authentication"] = base64.b64encode(hashlib.sha256((secret + auth["challenge"]).encode()).digest()).decode()
    ws.send({"op": 1, "d": ident})
    try:
        r = ws.recv()
    except ConnectionError:
        raise RuntimeError("La contraseña de OBS no es correcta (Ajustes → OBS).")
    if r.get("op") != 2:
        ws.close()
        raise RuntimeError("OBS rechazó la conexión.")
    return ws


def request(kind, data=None):
    with _lock:
        ws = _session()
        try:
            ws.send({"op": 6, "d": {"requestType": kind, "requestId": "gd", "requestData": data or {}}})
            while True:
                r = ws.recv()
                if r.get("op") == 7:
                    st = (r.get("d") or {}).get("requestStatus") or {}
                    if not st.get("result"):
                        raise RuntimeError("OBS: " + (st.get("comment") or f"no se pudo ({kind})"))
                    return (r.get("d") or {}).get("responseData") or {}
        finally:
            ws.close()


def do(action):
    """action: grabar | pausa | transmitir | repeticion | camara | escena:<nombre>"""
    action = str(action or "")
    if action.startswith("escena:"):
        return request("SetCurrentProgramScene", {"sceneName": action.split(":", 1)[1].strip()})
    if action not in ACTIONS:
        raise ValueError("acción de OBS desconocida")
    return request(ACTIONS[action][0])


def status():
    """Para Ajustes: si OBS responde, sus escenas y si está grabando o transmitiendo."""
    try:
        scenes = request("GetSceneList")
        rec = request("GetRecordStatus")
        stream = request("GetStreamStatus")
        return {"ok": True, "escenas": [s.get("sceneName") for s in reversed(scenes.get("scenes") or [])],
                "escena": scenes.get("currentProgramSceneName"),
                "grabando": bool(rec.get("outputActive")), "transmitiendo": bool(stream.get("outputActive"))}
    except Exception as e:
        return {"ok": False, "error": str(e)}
