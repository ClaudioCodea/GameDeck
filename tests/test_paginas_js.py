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
