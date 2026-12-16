"""El JavaScript de las páginas tiene que funcionar en iPads viejos (Safari 11+, ES2017)."""
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
PAGES = ["app/web/index.html", "app/web/bienvenida.html", "docs/conectar.html", "docs/index.html"]
NODE = shutil.which("node")


def _acorn():
    if not NODE:
        return False
    return subprocess.run([NODE, "-e", "require('acorn')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _acorn(), reason="hace falta Node.js con el paquete acorn")
@pytest.mark.parametrize("page", PAGES)
def test_javascript_es2017(page):
    html = open(os.path.join(ROOT, page), encoding="utf-8").read()
    code = "\n;\n".join(m for m in re.findall(r"<script>([\s\S]*?)</script>", html))
    if not code.strip():
        return
    r = subprocess.run([NODE, "-e", "require('acorn').parse(require('fs').readFileSync(0, 'utf8'), {ecmaVersion: 2017})"],
                       input=code, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, f"{page}: {r.stderr.strip().splitlines()[-1] if r.stderr else ''}"


@pytest.mark.skipif(not _acorn(), reason="hace falta Node.js con el paquete acorn")
@pytest.mark.parametrize("path", ["app/web/i18n.js", "docs/i18n.js"])
def test_traductor_es2017(path):
    code = open(os.path.join(ROOT, path), encoding="utf-8").read()
    r = subprocess.run([NODE, "-e", "require('acorn').parse(require('fs').readFileSync(0, 'utf8'), {ecmaVersion: 2017})"],
                       input=code, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr


@pytest.mark.skipif(not NODE, reason="hace falta Node.js")
def test_ingles_y_espanol():
    js = """
    Object.defineProperty(globalThis, 'navigator', {value: {language: process.argv[1]}, configurable: true}); global.localStorage = {getItem: () => null};
    global.document = {documentElement: {}, body: null, addEventListener() {}}; global.window = global;
    require(process.argv[2]);
    const t = window.gdT;
    console.log(JSON.stringify([window.GD_LANG, t('Ajustes'), t('Perfil: Halo'), t('⚠ GPU a 84 °C (tu límite: 83 °C)'),
      t('línea 2: escribe qué abrir'), t('Insurgency: Sandstorm'), t('3 tirones en los últimos 10 segundos.'),
      t('Consumo actual 11 W · original 75 W.')]));
    """
    def run(lang):
        r = subprocess.run([NODE, "-e", js, lang, os.path.join(ROOT, "app/web/i18n.js")], capture_output=True, text=True, timeout=20)
        assert r.returncode == 0, r.stderr
        return __import__("json").loads(r.stdout)
    en = run("en-US")
    assert en == ["en", "Settings", "Profile: Halo", "⚠ GPU at 84 °C (your limit: 83 °C)",
                  "line 2: enter what to open", "Insurgency: Sandstorm", "3 stutters in the last 10 seconds.",
                  "Current draw 11 W · original 75 W."]
    es = run("es-MX")
    assert es[0] == "es" and es[1] == "Ajustes" and es[5] == "Insurgency: Sandstorm"


def test_el_codigo_nunca_va_en_la_consulta():
    # Lo que va después de ? llega al servidor de la página; lo que va después de #, no
    for page in ("app/web/index.html", "app/web/bienvenida.html"):
        html = open(os.path.join(ROOT, page), encoding="utf-8").read()
        assert not re.search(r"\?(agregar|c)=", html), page


def test_campos_con_comillas_bien_cerradas():
    # value=""${...}" dejaba vacío el campo al editar un botón
    html = open(os.path.join(ROOT, "app/web/index.html"), encoding="utf-8").read()
    assert '=""${' not in html
