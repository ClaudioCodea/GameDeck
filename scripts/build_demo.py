"""Genera docs/demo.html (GameDeck de demostración) a partir de index.html + botones.json.
Correr cada vez que cambie el panel para que la demo quede igual."""
import base64, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
html = open(os.path.join(ROOT, "app", "web", "index.html"), encoding="utf-8").read()
cfg = json.load(open(os.path.join(HERE, "botones_demo.json"), encoding="utf-8"))
MIC = {"mic_silenciar": "mic_mute", "mic_subir": "mic_up", "mic_bajar": "mic_down"}
STEAM = re.compile(r"^steam://(?:rungameid|run)/(\d+)")
portadas = os.path.join(HERE, "portadas")
groups = []
for gi, g in enumerate(cfg.get("grupos", [])):
    items = []
    for bi, b in enumerate(g.get("botones", [])):
        it = {"id": f"{gi}-{bi}", "label": b.get("texto", "?"), "icon": b.get("icono", ""),
              "confirm": bool(b.get("confirmar")), "demo": MIC.get(b.get("sistema"), ""),
              "game": bool(b.get("carpeta")), "pos": b.get("portada_posicion", "")}
        p = b.get("portada")
        it["cover"] = bool(p) or bool(STEAM.match(str(b.get("abrir", ""))))
        # solo se incrustan portadas propias (p. ej. ISMC); las demás se ven como recuadro
        if isinstance(p, str) and p == "ismc.jpg" and os.path.isfile(os.path.join(portadas, p)):
            it["src"] = "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(portadas, p), "rb").read()).decode()
        items.append(it)
    groups.append({"title": g.get("titulo", ""), "show": g.get("mostrar", ""), "buttons": items})
out = html.replace("/*FORCE_DEMO*/false", "true").replace("/*DEMO_CONFIG*/null", json.dumps(groups, ensure_ascii=False))
i18n = open(os.path.join(ROOT, "app", "web", "i18n.js"), encoding="utf-8").read()
out = out.replace('<script src="i18n.js"></script>', "<script>\n" + i18n + "\n</script>")
out = out.replace("<title>GameDeck</title>", "<title>GameDeck demo</title>")
out = out.replace("<h1>GameDeck</h1>", "<h1>GameDeck · Demo</h1>")
open(os.path.join(ROOT, "docs", "demo.html"), "w", encoding="utf-8").write(out)
print("demo.html", len(out), "bytes,", sum(len(g["buttons"]) for g in groups), "botones")
