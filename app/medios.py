"""Lo que suena ahora en la PC (Spotify, YouTube en el navegador, reproductor de Windows…).

Usa los controles multimedia de Windows (los mismos del recuadro de volumen), así que funciona con
cualquier app que los muestre, sin cuentas ni claves de Spotify. Si no se puede, el panel lo oculta.
"""
import asyncio
import threading
import time

_cache = {"t": 0.0, "data": None}
_lock = threading.Lock()
APPS = {"spotify": "Spotify", "chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "brave": "Brave",
        "opera": "Opera", "zunemusic": "Reproductor multimedia", "music.ui": "Reproductor multimedia",
        "vlc": "VLC", "applemusic": "Apple Music", "deezer": "Deezer", "tidal": "TIDAL", "amazon": "Amazon Music"}

try:
    from winrt.windows.media.control import \
        GlobalSystemMediaTransportControlsSessionManager as _Manager   # noqa: N814
    AVAILABLE = True
except Exception:          # sin el paquete o fuera de Windows
    _Manager = None
    AVAILABLE = False


def _app_name(aumid):
    a = (aumid or "").lower()
    for k, v in APPS.items():
        if k in a:
            return v
    return (aumid or "").split("!")[0].replace(".exe", "") or None


async def _read():
    mgr = await _Manager.request_async()
    s = mgr.get_current_session()
    if s is None:
        return {"disponible": True, "sonando": False}
    props = await s.try_get_media_properties_async()
    info = s.get_playback_info()
    status = int(info.playback_status) if info else 0     # 4 = reproduciendo, 5 = en pausa
    return {"disponible": True, "sonando": status in (4, 5), "pausa": status == 5,
            "titulo": props.title or "", "artista": props.artist or props.album_artist or "",
            "album": props.album_title or "", "app": _app_name(s.source_app_user_model_id)}


async def _control(op):
    mgr = await _Manager.request_async()
    s = mgr.get_current_session()
    if s is None:
        return False
    fn = {"anterior": s.try_skip_previous_async, "pausa": s.try_toggle_play_pause_async,
          "siguiente": s.try_skip_next_async}[op]
    return bool(await fn())


def now_playing(max_age=1.5):
    if not AVAILABLE:
        return {"disponible": False}
    with _lock:
        if _cache["data"] is not None and time.time() - _cache["t"] < max_age:
            return _cache["data"]
        try:
            data = asyncio.run(_read())
        except Exception as e:
            data = {"disponible": True, "sonando": False, "error": str(e)}
        _cache.update(t=time.time(), data=data)
        return data


def control(op, press_keys=None):
    """anterior | pausa | siguiente. Si Windows no lo permite, usa las teclas multimedia."""
    if op not in ("anterior", "pausa", "siguiente"):
        raise ValueError("acción desconocida")
    ok = False
    if AVAILABLE:
        try:
            ok = asyncio.run(_control(op))
        except Exception:
            ok = False
    if not ok and press_keys:
        press_keys([{"anterior": "media_prev", "pausa": "media_play", "siguiente": "media_next"}[op]])
    _cache["t"] = 0.0
