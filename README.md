# GameDeck

Panel para monitorear y controlar una PC con Windows desde un iPad, celular o navegador
de la misma red: FPS, temperaturas, uso de CPU/GPU, accesos directos a juegos con portadas,
menú del juego abierto, audio, Bluetooth, mandos, ventiladores y plan de energía.

## Estructura
- `app/` — servidor (Python) y página del panel (`app/web/index.html`).
- `scripts/` — herramientas de desarrollo (`iniciar.bat`, `build_demo.py`).
- `docs/` — página web pública (lista para GitHub Pages).
- `.github/workflows/build.yml` — compila `GameDeck.exe` en Windows y publica el .zip.

## Desarrollo
```
pip install -r requirements.txt
python app/server.py        # como administrador
```

## Publicar una versión
Crea una etiqueta `vX.Y.Z` (por ejemplo desde GitHub > Releases > Draft a new release).
GitHub Actions compila el programa, agrega PresentMon y LibreHardwareMonitor con sus
licencias, y sube `GameDeck-vX.Y.Z.zip` a la versión.

## Demo
`python scripts/build_demo.py` genera `docs/demo.html`: el mismo panel con datos de ejemplo,
para verlo sin una PC.

## Licencia
GameDeck es software libre bajo la [GNU GPL v3](LICENSE): puedes usarlo, estudiarlo,
modificarlo y compartirlo, siempre que tus versiones también se publiquen bajo GPLv3
con su código fuente. Los componentes de terceros conservan sus licencias
(ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
