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

## Seguridad

GameDeck controla tu PC (abre programas, aprieta teclas, apaga), así que trátalo como un control remoto:

- **Solo red local y Tailscale.** Rechaza conexiones desde internet. La regla del firewall abre el puerto solo en
  redes *privadas* y de dominio, nunca en redes públicas (cafeterías, escuelas, hoteles); Tailscale funciona en cualquiera.
- **PIN de 6 dígitos para todo**, también para leer datos (juegos, componentes, botones). Tras 5 intentos fallidos el
  dispositivo espera cada vez más; con 30 fallos en la red se bloquea todo 15 min, salvo tus dispositivos ya conocidos.
- **Contra páginas web maliciosas:** revisa los encabezados Host y Origin (DNS rebinding, CSRF) y solo acepta JSON.
- **Registro de actividad** en `actividad.log` (carpeta de datos): PIN equivocados, dispositivos nuevos, botones usados
  y cambios. Ajustes → Seguridad avisa cuando un dispositivo nuevo entra con tu PIN.
- **Actualizaciones verificadas** con SHA-256 contra el manifiesto de la versión publicada.
- **Sin cuentas, sin nube, sin telemetría.** Nada sale de tu PC salvo las portadas de Steam y la búsqueda de actualizaciones en GitHub.

Límites que conviene saber: la conexión dentro de tu red es HTTP sin cifrar (por Tailscale sí va cifrada), así que en
una red que no controlas alguien podría ver el PIN. No publiques capturas de tu QR, código de conexión ni PIN.
¿Encontraste un problema de seguridad? Abre un *issue* sin dar los detalles y te contacto en privado.

## Licencia
GameDeck es software libre bajo la [GNU GPL v3](LICENSE): puedes usarlo, estudiarlo,
modificarlo y compartirlo, siempre que tus versiones también se publiquen bajo GPLv3
con su código fuente. Los componentes de terceros conservan sus licencias
(ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
