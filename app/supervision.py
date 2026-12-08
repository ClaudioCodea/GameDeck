"""
Supervisión: últimos 15 minutos de rendimiento, tirones (stutters), alertas y resumen de cada partida.

- Cada segundo el muestreador llama a tick(): se guarda un punto (FPS, 1 % bajo, peor frametime,
  temperaturas, uso, VRAM) y se buscan tirones y motivos de alerta.
- Todo lo que tiene más de 15 minutos se borra solo (también los resúmenes de partidas,
  15 minutos después de cerrar el juego).
- Las horas jugadas sí se guardan para siempre en estadisticas.json (las usa la biblioteca).
- El resumen de cada partida (sin gráficas) se guarda en historial.json para comparar partidas.
"""
import json
import os
import statistics
import threading
import time
from collections import deque

import rutas

KEEP = 15 * 60                       # segundos que se conserva todo
STUTTER_MIN_MS = 25.0                # un tirón dura al menos esto...
STUTTER_FACTOR = 2.5                 # ...y es 2.5 veces más lento que lo normal
ALERT_HOLD = 5                       # segundos seguidos antes de avisar
ALERT_COOLDOWN = 120                 # no repetir la misma alerta antes de esto
DEFAULTS = {"activas": True, "gpu_temp": 83, "cpu_temp": 90, "vram_pct": 95, "tirones": True}
CFG_FILE = rutas.data("alertas.json")
STATS_FILE = rutas.data("estadisticas.json")
HIST_FILE = rutas.data("historial.json")
HIST_MAX = 300                       # partidas guardadas en el historial
HIST_MIN_SECONDS = 60                # no guardar aperturas de un momento

_lock = threading.Lock()


def _now():
    return time.time()


# ------------------------------------------------------------------ configuración de alertas
def alert_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CFG_FILE, encoding="utf-8-sig") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return cfg


def set_alert_config(data):
    cfg = alert_config()
    if "activas" in data:
        cfg["activas"] = bool(data["activas"])
    if "tirones" in data:
        cfg["tirones"] = bool(data["tirones"])
    for k, lo, hi in (("gpu_temp", 60, 100), ("cpu_temp", 60, 105), ("vram_pct", 50, 100)):
        if k in data:
            cfg[k] = int(min(hi, max(lo, float(data[k]))))
    tmp = CFG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.replace(tmp, CFG_FILE)
    return cfg


# ------------------------------------------------------------------ horas jugadas (permanente)
def load_stats():
    try:
        with open(STATS_FILE, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _add_playtime(key, seconds, end):
    if not key or seconds <= 0:
        return
    with _lock:
        st = load_stats()
        e = st.setdefault(key, {"segundos": 0, "ultima": 0})
        e["segundos"] = int(e.get("segundos", 0) + seconds)
        e["ultima"] = int(max(e.get("ultima", 0), end))
        tmp = STATS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        os.replace(tmp, STATS_FILE)


# ------------------------------------------------------------------ historial de partidas (permanente)
HIST_FIELDS = ("id", "clave", "juego", "inicio", "fin", "segundos", "fps", "bajo1", "bajo01",
               "cpu_max", "gpu_max", "vram_max", "tirones", "alertas", "perfil")


def load_history():
    try:
        with open(HIST_FILE, encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _save_history(items):
    tmp = HIST_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items[-HIST_MAX:], f, ensure_ascii=False)
    os.replace(tmp, HIST_FILE)


def add_history(summary, perfil=None):
    if (summary.get("segundos") or 0) < HIST_MIN_SECONDS:
        return
    e = {k: summary.get(k) for k in HIST_FIELDS}
    e["perfil"] = perfil
    with _lock:
        items = [x for x in load_history() if x.get("id") != e["id"]]
        items.append(e)
        _save_history(items)


def history():
    """Más recientes primero, con la comparación contra la partida anterior del mismo juego."""
    items = load_history()
    prev = {}
    for e in items:                                 # de la más vieja a la más nueva
        p = prev.get(e.get("clave"))
        if p and e.get("fps") and p.get("fps"):
            e["dif_fps"] = round(e["fps"] - p["fps"], 1)
        if p and e.get("bajo1") and p.get("bajo1"):
            e["dif_bajo1"] = round(e["bajo1"] - p["bajo1"], 1)
        prev[e.get("clave")] = e
    return items[::-1]


def clear_history(clave=None):
    with _lock:
        items = [] if not clave else [x for x in load_history() if x.get("clave") != clave]
        _save_history(items)


# ------------------------------------------------------------------ partida en curso
class Session:
    """Resume una partida completa aunque dure horas (con un histograma, no guarda cada cuadro)."""

    def __init__(self, key, label, start):
        self.key, self.label, self.start = key, label, start
        self.hist = {}                # frametime redondeado a 0.5 ms -> cuántos cuadros
        self.frames = 0
        self.fps_sum = self.fps_n = 0
        self.cpu_max = self.gpu_max = self.vram_max = None
        self.stutters = 0
        self.alerts = 0
        self.points = []              # cada 10 s: [t, fps, cpuT, gpuT]
        self._bucket = []
        self._saved = start           # para guardar horas jugadas cada minuto

    def add(self, t, fts, fps, cpu_t, gpu_t, vram_pct):
        for ms in fts:
            k = min(500.0, round(ms * 2) / 2)
            self.hist[k] = self.hist.get(k, 0) + 1
        self.frames += len(fts)
        if fps is not None:
            self.fps_sum += fps
            self.fps_n += 1
        self.cpu_max = _mx(self.cpu_max, cpu_t)
        self.gpu_max = _mx(self.gpu_max, gpu_t)
        self.vram_max = _mx(self.vram_max, vram_pct)
        self._bucket.append((fps, cpu_t, gpu_t))
        if len(self._bucket) >= 10:
            self._flush(t)

    def _flush(self, t):
        b, self._bucket = self._bucket, []
        avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None
        self.points.append([round(t), avg([x[0] for x in b if x[0] is not None]),
                            avg([x[1] for x in b if x[1] is not None]), avg([x[2] for x in b if x[2] is not None])])

    def _low(self, pct):
        """FPS del pct % de cuadros más lentos (1 % bajo, 0.1 % bajo)."""
        if not self.frames:
            return None
        need = max(1, int(self.frames * pct / 100))
        seen = total_ms = 0
        for ms in sorted(self.hist, reverse=True):
            c = min(self.hist[ms], need - seen)
            seen += c
            total_ms += c * ms
            if seen >= need:
                break
        return round(1000 / (total_ms / seen), 1) if seen else None

    def summary(self, end=None, final=False):
        end = end or _now()
        if final and self._bucket:
            self._flush(end)
        return {"id": f"{self.key}-{int(self.start)}", "clave": self.key, "juego": self.label,
                "inicio": round(self.start), "fin": round(end), "segundos": round(end - self.start),
                "fps": round(self.fps_sum / self.fps_n, 1) if self.fps_n else None,
                "bajo1": self._low(1), "bajo01": self._low(0.1),
                "cpu_max": self.cpu_max, "gpu_max": self.gpu_max, "vram_max": self.vram_max,
                "tirones": self.stutters, "alertas": self.alerts, "puntos": self.points[-400:]}


def _mx(a, b):
    if b is None:
        return a
    return b if a is None else max(a, b)


# ------------------------------------------------------------------ supervisor
class Supervisor:
    def __init__(self):
        self.points = deque()         # [t, fps, bajo1, peor_ms, cpuT, gpuT, cpuU, gpuU, vram%, app]
        self.stutters = deque()       # [t, ms, app]
        self.alerts = deque()         # {id, t, tipo, msg}
        self.summaries = deque()      # resúmenes de partidas terminadas
        self.session = None
        self.live_ft = []             # frametimes del último segundo (para la gráfica en vivo)
        self._held = {}               # alerta -> segundos seguidos
        self._last_alert = {}         # alerta -> cuándo se avisó
        self._recent_ft = deque(maxlen=600)
        self._cpu_clock_max = None
        self._seq = 0
        self.on_game_start = None     # perfiles por juego
        self.on_game_end = None
        self.profile_label = None     # texto del perfil aplicado (para el historial)

    # -- llamado cada segundo
    def tick(self, state, frames, game, game_key, gpu_reasons=None, cpu_clock=None):
        t = _now()
        cpu, gpu, fps = state.get("cpu") or {}, state.get("gpu") or {}, state.get("fps") or {}
        app = fps.get("app")
        fts = [ms for _, ms in frames]
        vram = None
        if gpu.get("vram_used") is not None and gpu.get("vram_total"):
            vram = round(gpu["vram_used"] / gpu["vram_total"] * 100, 1)

        # tirones: cuadros mucho más lentos que lo normal de los últimos segundos
        base = statistics.median(self._recent_ft) if len(self._recent_ft) >= 30 else None
        new_stutters = 0
        for ft_t, ms in frames:
            # Solo en juegos: en el escritorio o el navegador los cuadros son irregulares por naturaleza.
            if game and base and ms >= STUTTER_MIN_MS and ms >= base * STUTTER_FACTOR:
                self.stutters.append([round(ft_t, 2), round(ms, 1), app])
                new_stutters += 1
            self._recent_ft.append(ms)
        if not frames:
            self._recent_ft.clear()

        with _lock:
            self.live_ft = _downsample_max(fts, 120)
            self.points.append([round(t), fps.get("value"), fps.get("low1"), round(max(fts), 1) if fts else None,
                                cpu.get("temp"), gpu.get("temp"), cpu.get("usage"), gpu.get("usage"), vram, app])

        self._sessions(t, game, game_key, fts, fps.get("value"), cpu.get("temp"), gpu.get("temp"), vram, new_stutters)
        self._check_alerts(t, cpu, gpu, vram, gpu_reasons, cpu_clock)
        self._prune(t)

    def _sessions(self, t, game, key, fts, fps, cpu_t, gpu_t, vram, stutters):
        cur = self.session
        label = (game or {}).get("label")
        if cur and (not game or cur.key != key):
            s = cur.summary(t, final=True)
            with _lock:
                self.summaries.append(s)
            threading.Thread(target=self._save_history, args=(s, cur.key), daemon=True).start()
            _add_playtime(cur.key, t - cur._saved, t)
            self.session = None
            if self.on_game_end:
                threading.Thread(target=self.on_game_end, args=(cur.key,), daemon=True).start()
        if game and not self.session:
            self.session = Session(key, label, (game or {}).get("start") or t)
            if self.on_game_start:
                threading.Thread(target=self.on_game_start, args=(key,), daemon=True).start()
        if self.session:
            s = self.session
            s.add(t, fts, fps, cpu_t, gpu_t, vram)
            s.stutters += stutters
            if t - s._saved >= 60:       # horas jugadas a salvo aunque se apague la PC
                _add_playtime(s.key, t - s._saved, t)
                s._saved = t

    def _check_alerts(self, t, cpu, gpu, vram, reasons, cpu_clock):
        cfg = alert_config()
        if not cfg["activas"]:
            self._held.clear()
            return
        cpu_t, gpu_t = cpu.get("temp"), gpu.get("temp")
        conds = {
            "gpu_temp": (gpu_t is not None and gpu_t >= cfg["gpu_temp"],
                         f"GPU a {gpu_t:.0f} °C (tu límite: {cfg['gpu_temp']} °C)" if gpu_t is not None else ""),
            "cpu_temp": (cpu_t is not None and cpu_t >= cfg["cpu_temp"],
                         f"CPU a {cpu_t:.0f} °C (tu límite: {cfg['cpu_temp']} °C)" if cpu_t is not None else ""),
            "vram": (vram is not None and vram >= cfg["vram_pct"],
                     f"VRAM casi llena: {vram:.0f} % en uso. Baja la calidad de texturas si notas tirones." if vram is not None else ""),
        }
        # GPU bajando su velocidad por calor o por falla de energía (NVIDIA)
        if reasons:
            conds["gpu_throttle"] = (True, "La GPU está bajando su velocidad por " + reasons + ".")
        # CPU bajando su velocidad: reloj muy por debajo de su máximo, con carga y caliente
        if cpu_clock:
            self._cpu_clock_max = max(self._cpu_clock_max or 0, cpu_clock)
            hot = cpu_t is not None and cpu_t >= 85
            busy = (cpu.get("usage") or 0) >= 60
            low = self._cpu_clock_max and cpu_clock < self._cpu_clock_max * 0.75
            conds["cpu_throttle"] = (bool(hot and busy and low),
                                     f"El CPU bajó su velocidad a {cpu_clock / 1000:.1f} GHz por calor ({cpu_t:.0f} °C)." if cpu_t else "")
        if cfg["tirones"] and self.session:
            recent = sum(1 for s in self.stutters if t - s[0] <= 10)
            conds["tirones"] = (recent >= 5, f"{recent} tirones en los últimos 10 segundos.")
        for kind, (active, msg) in conds.items():
            if not active:
                self._held[kind] = 0
                continue
            self._held[kind] = self._held.get(kind, 0) + 1
            hold = 1 if kind == "tirones" else ALERT_HOLD
            if self._held[kind] >= hold and t - self._last_alert.get(kind, 0) >= ALERT_COOLDOWN:
                self._last_alert[kind] = t
                self._seq += 1
                with _lock:
                    self.alerts.append({"id": self._seq, "t": round(t), "tipo": kind, "msg": msg,
                                        "juego": self.session.label if self.session else None})
                if self.session:
                    self.session.alerts += 1

    def _prune(self, t):
        with _lock:
            for dq, idx in ((self.points, 0), (self.stutters, 0)):
                while dq and t - dq[0][idx] > KEEP:
                    dq.popleft()
            while self.alerts and t - self.alerts[0]["t"] > KEEP:
                self.alerts.popleft()
            while self.summaries and t - self.summaries[0]["fin"] > KEEP:
                self.summaries.popleft()

    def _save_history(self, summary, key):
        try:
            add_history(summary, self.profile_label(key) if self.profile_label else None)
        except Exception as e:
            print(f"[Historial] {e}")

    def clear(self):
        with _lock:
            self.points.clear()
            self.stutters.clear()
            self.alerts.clear()
            self.summaries.clear()

    # -- lo que ve el panel
    def live(self):
        """Para /api/stats: frametimes del último segundo, alertas y resúmenes recientes."""
        t = _now()
        with _lock:
            return {"ft": list(self.live_ft),
                    "alertas": [a for a in self.alerts if t - a["t"] <= 60],
                    "resumen": next(({"id": s["id"], "juego": s["juego"]} for s in reversed(self.summaries)
                                     if t - s["fin"] <= 60), None)}

    def report(self):
        """Para la pestaña Supervisión: todo lo de los últimos 15 minutos."""
        with _lock:
            out = {"ahora": round(_now()), "conserva": KEEP,
                   "puntos": list(self.points), "tirones": list(self.stutters),
                   "alertas": list(self.alerts), "partidas": list(self.summaries)[::-1],
                   "config": alert_config()}
        if self.session:
            out["en_curso"] = self.session.summary(_now())
        return out


def _downsample_max(values, n):
    """Reduce la lista a n valores quedándose con el peor de cada tramo (los picos no se pierden)."""
    if len(values) <= n:
        return [round(v, 1) for v in values]
    step = len(values) / n
    return [round(max(values[int(i * step):max(int(i * step) + 1, int((i + 1) * step))]), 1) for i in range(n)]
