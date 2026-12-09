"""La página Conectar (JavaScript) tiene que leer exactamente los códigos que genera la PC (Python)."""
import json
import os
import shutil
import subprocess

import pytest

import codigo

PAGE = os.path.join(os.path.dirname(__file__), "..", "docs", "conectar.html")
NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="hace falta Node.js")
def test_la_pagina_lee_los_codigos_de_la_pc():
    src = open(PAGE, encoding="utf-8").read()
    start, end = src.index("  var ALPHABET"), src.index("  window.gdDecode = decode;")
    casos = [(ip, pin) for ip in ("192.168.0.23", "10.0.0.5", "172.16.4.9", "100.101.5.7", "10.200.30.40")
             for pin in ("000000", "039522", "999999")]
    codes = [codigo.encode(ip, pin) for ip, pin in casos]
    js = src[start:end] + f"""
var out = {json.dumps(codes)}.map(function (c) {{ var r = decode(c); return [r.ip, r.pin]; }});
var bad; try {{ decode('ZZZ-ZZZ-ZZZ'); bad = 'aceptó un código inválido'; }} catch (e) {{ bad = null; }}
console.log(JSON.stringify({{out: out, bad: bad}}));"""
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    res = json.loads(r.stdout)
    assert res["out"] == [list(x) for x in casos]
    assert res["bad"] is None
