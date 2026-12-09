"""Lecturas de LibreHardwareMonitor con PCs de distintas marcas (árboles de ejemplo)."""
import lhm


def S(text, sid, value):
    return {"Text": text, "SensorId": sid, "Value": value, "Children": []}


def H(text, children):
    return {"Text": text, "Children": children}


RYZEN_RADEON = H("PC", [
    H("AMD Ryzen 7 5800X", [
        H("Temperatures", [S("Core (Tctl/Tdie)", "/amdcpu/0/temperature/2", "71.2 °C"), S("CCD1 (Tdie)", "/amdcpu/0/temperature/3", "60 °C")]),
        H("Clocks", [S("Bus Speed", "/amdcpu/0/clock/0", "100 MHz"), S("Core #1", "/amdcpu/0/clock/1", "4500 MHz"), S("Core #2", "/amdcpu/0/clock/2", "4300 MHz")]),
        H("Powers", [S("Package", "/amdcpu/0/power/0", "88.4 W")])]),
    H("AMD Radeon(TM) Graphics", [  # integrada del CPU
        H("Data", [S("GPU Memory Total", "/gpu-amd/0/smalldata/2", "512 MB"), S("GPU Memory Used", "/gpu-amd/0/smalldata/1", "400 MB")])]),
    H("AMD Radeon RX 6700 XT", [
        H("Temperatures", [S("GPU Core", "/gpu-amd/1/temperature/0", "55 °C")]),
        H("Load", [S("GPU Core", "/gpu-amd/1/load/0", "97 %")]),
        H("Powers", [S("GPU Package", "/gpu-amd/1/power/0", "186 W")]),
        H("Data", [S("GPU Memory Total", "/gpu-amd/1/smalldata/2", "12272 MB"), S("GPU Memory Used", "/gpu-amd/1/smalldata/1", "6100 MB")])]),
])

LAPTOP_INTEL = H("PC", [
    H("Intel Core i7-1260P", [
        H("Temperatures", [S("CPU Package", "/intelcpu/0/temperature/0", "66 °C"), S("Distance to TjMax", "/intelcpu/0/temperature/1", "34 °C")]),
        H("Clocks", [S("CPU Core #1", "/intelcpu/0/clock/1", "3100 MHz")])]),
    H("Intel(R) Iris(R) Xe Graphics", [
        H("Load", [S("D3D 3D", "/gpu-intel-integrated/0/load/0", "20 %")]),
        H("Data", [S("D3D Dedicated Memory Total", "/gpu-intel-integrated/0/smalldata/0", "128 MB"),
                   S("D3D Dedicated Memory Used", "/gpu-intel-integrated/0/smalldata/1", "120 MB")])]),
])


def test_ryzen_temperatura_y_relojes():
    assert lhm.cpu_temp(RYZEN_RADEON) == 71.2
    assert lhm.cpu_clock(RYZEN_RADEON) is not None          # "Core #1" de AMD, no "Bus Speed"


def test_elige_la_radeon_dedicada_y_no_la_integrada():
    g = lhm.gpu(RYZEN_RADEON)
    assert g["name"] == "AMD Radeon RX 6700 XT"
    assert g["temp"] == 55 and g["usage"] == 97
    assert 11 < g["vram_total"] < 12.1


def test_consumo_en_watts():
    assert lhm.power(RYZEN_RADEON) == {"cpu": 88.4, "gpu": 186}


def test_laptop_intel_sin_vram_falsa():
    assert lhm.cpu_temp(LAPTOP_INTEL) == 66                  # no "Distance to TjMax"
    g = lhm.gpu(LAPTOP_INTEL)
    assert g["vram_total"] is None and g["vram_used"] is None   # integrada: no alertar "VRAM llena"


def test_cpu_con_nombre_desconocido_usa_la_mayor():
    t = H("PC", [H("CPU", [H("T", [S("Algo nuevo", "/amdcpu/0/temperature/9", "63 °C"),
                                   S("Distance to TjMax", "/intelcpu/0/temperature/1", "90 °C")])])])
    assert lhm.cpu_temp(t) == 63


def test_sin_datos():
    assert lhm.cpu_temp(H("PC", [])) is None
    assert lhm.gpu(H("PC", [])) is None
