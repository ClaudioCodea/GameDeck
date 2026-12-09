import json

import perfiles
import supervision as sv


def test_bajo_1_por_ciento():
    s = sv.Session("steam:1", "Juego", 0)
    fts = [10.0] * 990 + [50.0] * 10              # 1 % de cuadros a 50 ms (20 FPS)
    s.add(1, fts, 100, 60, 60, 50)
    r = s.summary(end=120, final=True)
    assert r["bajo1"] == 20.0
    assert r["fps"] == 100


def _summary(i, fps, b1, inicio):
    return {"id": f"steam:1-{i}", "clave": "steam:1", "juego": "Juego", "inicio": inicio, "fin": inicio + 600,
            "segundos": 600, "fps": fps, "bajo1": b1, "bajo01": b1, "cpu_max": 70, "gpu_max": 84,
            "vram_max": 60, "tirones": 40, "alertas": 0, "puntos": [[1, 2, 3, 4]]}


def test_historial_compara_con_la_anterior_y_no_guarda_graficas():
    sv.clear_history()
    sv.add_history(_summary(1, 80, 50, 1000))
    sv.add_history(_summary(2, 86, 45, 5000), perfil="ventiladores al máximo")
    sv.add_history(dict(_summary(3, 99, 99, 9000), segundos=20))      # menos de 1 min: no se guarda
    h = sv.history()
    assert [x["id"] for x in h] == ["steam:1-2", "steam:1-1"]
    assert h[0]["dif_fps"] == 6 and h[0]["dif_bajo1"] == -5
    assert h[0]["perfil"] == "ventiladores al máximo"
    assert "puntos" not in json.load(open(sv.HIST_FILE, encoding="utf-8"))[0]


def test_historial_tiene_tope():
    sv.clear_history()
    for i in range(sv.HIST_MAX + 20):
        sv.add_history(_summary(i, 60, 40, i * 1000))
    assert len(sv.load_history()) == sv.HIST_MAX


def test_recomendacion_con_partidas_calientes():
    sv.clear_history()
    sv.add_history(_summary(1, 80, 50, 1000))
    r = perfiles.recommend("steam:1", sv.history())
    assert r["perfil"]["plan"] == "hi"
    assert r["perfil"]["ventiladores"] == "maximo"              # llegó a 84 °C
    assert r["perfil"]["gpu_power"] < 75                         # bajar un poco el límite
    assert any("tirones" in x for x in r["razones"])


def test_recomendacion_sin_partidas():
    r = perfiles.recommend("steam:999", [])
    assert r["perfil"]["ventiladores"] == "auto"
    assert r["partidas"] == 0
