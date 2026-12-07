"""
Juego abierto: detecta qué juego de botones.json está corriendo (por su carpeta
de instalación, campo "carpeta") y permite controlar su ventana y su audio.
"""
import ctypes
import os
import threading
import time

import psutil

import conexiones


# ------------------------------------------------------------------ Ventanas
def _user32():
    return ctypes.windll.user32


def windows_for(pids):
    """Ventanas principales de esos procesos, la más grande primero."""
    import ctypes.wintypes as wt

    u = _user32()
    found = []
    proto = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        if not u.IsWindowVisible(hwnd) or u.GetWindow(hwnd, 4):  # 4 = GW_OWNER (popups)
            return True
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            r = wt.RECT()
            u.GetWindowRect(hwnd, ctypes.byref(r))
            area = 1 if u.IsIconic(hwnd) else max(1, (r.right - r.left) * (r.bottom - r.top))
            found.append((area, hwnd))
        return True

    u.EnumWindows(proto(cb), 0)
    return [h for _, h in sorted(found, reverse=True)]


def _focus(hwnd):
    u = _user32()
    u.ShowWindow(hwnd, 9)  # SW_RESTORE
    u.keybd_event(0x12, 0, 0, 0)  # pulsar Alt permite pasar la ventana al frente
    u.keybd_event(0x12, 0, 2, 0)
    u.SetForegroundWindow(hwnd)


def _press(*codes):
    u = _user32()
    for c in codes:
        u.keybd_event(c, 0, 1 if c in (0x5B,) else 0, 0)
        time.sleep(0.02)
    for c in reversed(codes):
        u.keybd_event(c, 0, (1 if c in (0x5B,) else 0) | 2, 0)
        time.sleep(0.02)


def gamebar_installed():
    """Las teclas Win+G / Win+Alt+R / Win+Alt+G las atiende Xbox Game Bar (protocolo ms-gamebar)."""
    try:
        import winreg
    except ImportError:
        return True  # fuera de Windows no aplica
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "ms-gamebar"))
        return True
    except OSError:
        return False


GAMEBAR_COMBOS = ({"win", "g"}, {"win", "alt", "r"}, {"win", "alt", "g"})
GAMEBAR_MSG = "Xbox Game Bar no está instalada. Instálala gratis desde Microsoft Store para grabar."


def check_gamebar(keys):
    if {str(k).lower() for k in keys} in GAMEBAR_COMBOS and not gamebar_installed():
        raise ValueError(GAMEBAR_MSG)


def _close_fallback(pids, wins, wait=4.0):
    """Algunos juegos (p. ej. Source) ignoran WM_CLOSE: si siguen abiertos, Alt+F4 a su ventana."""
    time.sleep(wait)
    if not any(psutil.pid_exists(p) for p in pids):
        return
    try:
        import ctypes.wintypes as wt

        _focus(wins[0])
        time.sleep(0.4)
        # Solo si el juego quedó al frente: un Alt+F4 en otra ventana (o en el escritorio,
        # que abre "Apagar Windows") sería peligroso.
        u = _user32()
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        if pid.value not in pids:
            print("[Juego] cerrar: el juego no quedó al frente; no mando Alt+F4 (usa Forzar cierre)")
            return
        _press(0x12, 0x73)  # Alt + F4
    except Exception as e:
        print(f"[Juego] cerrar: {e}")


# ---------------------------------------------------------------- Audio del juego
def _sessions(pids):
    from pycaw.pycaw import AudioUtilities

    out = []
    for s in AudioUtilities.GetAllSessions():
        try:
            if s.Process and s.Process.pid in pids:
                out.append(s)
        except Exception:
            pass
    return out


def _audio_state(pids):
    ss = _sessions(pids)
    if not ss:
        return None
    v = ss[0].SimpleAudioVolume
    return {"volume": round(v.GetMasterVolume() * 100), "muted": bool(v.GetMute())}


def _audio_op(pids, op):
    ss = _sessions(pids)
    if not ss:
        raise ValueError("el juego todavía no tiene audio activo")
    first = ss[0].SimpleAudioVolume
    mute = 0 if first.GetMute() else 1
    level = first.GetMasterVolume()
    if op == "vol_subir":
        level = min(1.0, level + 0.1)
    elif op == "vol_bajar":
        level = max(0.0, level - 0.1)
    for s in ss:
        v = s.SimpleAudioVolume
        if op == "silenciar":
            v.SetMute(mute, None)
        else:
            v.SetMasterVolume(level, None)
            if v.GetMute():
                v.SetMute(0, None)


# ------------------------------------------------------------------ Vigilante
class GameWatcher(threading.Thread):
    def __init__(self, get_buttons):
        super().__init__(daemon=True)
        self.get_buttons = get_buttons
        self.current = None  # lo que ve el iPad
        self._pids = set()

    def _games(self):
        out = []
        for bid, b in self.get_buttons()["byid"].items():
            c = b.get("carpeta")
            if c:
                path = os.path.normcase(os.path.abspath(os.path.expandvars(c))).rstrip("\\/") + os.sep
                out.append((bid, b, path))
        return out

    def scan(self):
        games = self._games()
        if not games:
            return None, set()
        best, pids_by = {}, {}
        for p in psutil.process_iter(["pid", "exe", "cmdline", "memory_info", "create_time"]):
            exe = p.info.get("exe")
            if not exe:
                continue
            ne = os.path.normcase(exe)
            matches = [g for g in games if ne.startswith(g[2])]
            if not matches:
                continue
            cmd = " ".join(p.info.get("cmdline") or []).lower()
            chosen = next((g for g in matches if g[1].get("argumento")
                           and g[1]["argumento"].lower() in cmd), None)
            if chosen is None:
                plain = [g for g in matches if not g[1].get("argumento")]
                chosen = plain[0] if plain else matches[0]
            bid = chosen[0]
            # todos los procesos de esa carpeta (para cerrar el juego completo)
            for g in matches:
                pids_by.setdefault(g[0], set()).add(p.info["pid"])
            rss = p.info["memory_info"].rss if p.info.get("memory_info") else 0
            if bid not in best or rss > best[bid]["rss"]:
                best[bid] = {"rss": rss, "start": p.info.get("create_time"), "exe": os.path.basename(exe)}
        if not best:
            return None, set()
        bid = max(best, key=lambda k: best[k]["rss"])
        b = self.get_buttons()["byid"][bid]
        info = {"id": bid, "label": b.get("texto", "Juego"), "start": best[bid]["start"],
                "exe": best[bid]["exe"]}
        return info, pids_by.get(bid, set())

    def run(self):
        while True:
            try:
                info, pids = self.scan()
                if info:
                    try:
                        info["audio"] = conexiones.run(_audio_state, pids, timeout=3)
                    except Exception:
                        info["audio"] = None
                self.current, self._pids = info, pids
            except Exception as e:
                print(f"[Juego] {e}")
            time.sleep(2)

    def do(self, op):
        if not self.current or not self._pids:
            raise ValueError("no hay ningún juego abierto")
        pids = set(self._pids)
        if op in ("silenciar", "vol_subir", "vol_bajar"):
            conexiones.run(_audio_op, pids, op)
            return
        if op == "forzar":
            for pid in pids:
                try:
                    psutil.Process(pid).kill()
                except psutil.Error:
                    pass
            return
        if op == "captura":
            _press(0x5B, 0x2C)  # Win + Impr Pant
            return
        if op == "grabar":
            if not gamebar_installed():
                raise ValueError(GAMEBAR_MSG)
            _press(0x5B, 0x12, ord("R"))  # Win + Alt + R
            return
        wins = windows_for(pids)
        if not wins:
            raise ValueError("no encontré la ventana del juego")
        h = wins[0]
        u = _user32()
        if op == "minimizar":
            u.ShowWindow(h, 6)  # SW_MINIMIZE
        elif op == "mostrar":
            _focus(h)
        elif op == "pantalla":
            _focus(h)
            time.sleep(0.3)
            _press(0x12, 0x0D)  # Alt + Enter
        elif op == "cerrar":
            for w in wins:
                u.PostMessageW(w, 0x10, 0, 0)  # WM_CLOSE: el juego cierra normal
            threading.Thread(target=_close_fallback, args=(pids, wins), daemon=True).start()
        else:
            raise ValueError("operación desconocida")
