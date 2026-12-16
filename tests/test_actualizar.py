import hashlib
import io
import json
import os
import zipfile

import pytest

import actualizar as a


def test_orden_de_versiones_con_betas():
    v = a._ver
    assert v("1.0.5") < v("v1.0.6-beta.1") < v("v1.0.6-beta.2") < v("v1.0.6-beta.10") < v("v1.0.6") < v("1.0.7") < v("1.1")


def test_una_beta_ofrece_la_siguiente(monkeypatch):
    rels = [{"tag_name": t, "prerelease": True, "assets": [{"name": "manifest.json"}, {"name": "GameDeck-parche-desde-1.0.6-beta.2.zip"}]}
            for t in ("v1.0.6-beta.2", "v1.0.6-beta.3")]
    monkeypatch.setattr(a, "_get", lambda url, timeout=20: json.dumps(rels).encode())
    monkeypatch.setattr(a, "beta_enabled", lambda: True)
    st = a.check("1.0.6-beta.2")
    assert (st["ultima"], st["estado"], st["metodo"]) == ("1.0.6-beta.3", "disponible", "parche")
    assert a.check("1.0.6-beta.3")["estado"] == "al_dia"


def _patch(files, desde="1.0.5", manifest_files=None, rutas=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("cambios.json", json.dumps({"desde": desde, "archivos": {k: 1 for k in (rutas or files)}}))
        for k, v in files.items():
            z.writestr("archivos/" + k, v)
    man = {"archivos": manifest_files if manifest_files is not None else
           {k: {"sha256": hashlib.sha256(v).hexdigest()} for k, v in files.items()}}
    return buf.getvalue(), man


@pytest.fixture
def app_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(a.rutas, "APP", str(tmp_path))
    monkeypatch.setitem(a.state, "actual", "1.0.5")
    (tmp_path / "GameDeck.exe").write_bytes(b"viejo")
    return tmp_path


def test_parche_reemplaza_y_guarda_el_viejo(app_dir):
    data, man = _patch({"GameDeck.exe": b"nuevo", "_internal/web/index.html": b"<html>"})
    a._apply_patch(data, man)
    assert (app_dir / "GameDeck.exe").read_bytes() == b"nuevo"
    assert (app_dir / ("GameDeck.exe" + a.OLD)).read_bytes() == b"viejo"


def test_parche_danado_no_toca_nada(app_dir):
    data, man = _patch({"GameDeck.exe": b"nuevo"}, manifest_files={"GameDeck.exe": {"sha256": "0" * 64}})
    with pytest.raises(ValueError, match="dañado"):
        a._apply_patch(data, man)
    assert (app_dir / "GameDeck.exe").read_bytes() == b"viejo"


def test_parche_para_otra_version(app_dir):
    data, man = _patch({"GameDeck.exe": b"nuevo"}, desde="1.0.3")
    with pytest.raises(ValueError, match="no es para tu versión"):
        a._apply_patch(data, man)


def test_parche_no_puede_salirse_de_la_carpeta(app_dir):
    data, man = _patch({"../fuera.exe": b"malo"})
    with pytest.raises(ValueError):
        a._apply_patch(data, man)
    assert not os.path.exists(os.path.join(os.path.dirname(app_dir), "fuera.exe"))


def test_canal_beta_elige_la_mas_alta(monkeypatch):
    rels = [{"tag_name": "v1.0.6", "prerelease": False, "assets": [{"name": "x"}]},
            {"tag_name": "v1.0.7-beta.1", "prerelease": True, "assets": [{"name": "x"}]},
            {"tag_name": "v1.0.7-beta.2", "prerelease": True, "assets": []},          # compilándose
            {"tag_name": "v1.0.8", "prerelease": False, "assets": [{"name": "x"}], "draft": True}]
    monkeypatch.setattr(a, "_get", lambda url, timeout=20: json.dumps(rels).encode())
    assert a._newest()["tag_name"] == "v1.0.7-beta.1"


def test_opciones_no_se_pisan():
    a.set_auto(False)
    a.set_beta(True)
    assert a.auto_enabled() is False and a.beta_enabled() is True
    a.set_auto(True)
    assert a.beta_enabled() is True
    a.set_beta(False)
