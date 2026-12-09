# GameDeck

[![Pruebas](https://github.com/ClaudioCodea/GameDeck/actions/workflows/pruebas.yml/badge.svg)](https://github.com/ClaudioCodea/GameDeck/actions/workflows/pruebas.yml)
[![Versión](https://img.shields.io/github/v/release/ClaudioCodea/GameDeck?label=versi%C3%B3n)](https://github.com/ClaudioCodea/GameDeck/releases/latest)
[![Licencia](https://img.shields.io/badge/licencia-GPLv3-blue)](LICENSE)

**Tu iPad, tablet o celular como el panel de tu PC gamer.** FPS, temperaturas, tus juegos con portada y los
controles que usas mientras juegas, sin superposiciones encima del juego. Gratis, de código abierto, para Windows.
*Also in English: the panel, installer and website switch to English automatically.*

**[Descargar](https://github.com/ClaudioCodea/GameDeck/releases/latest/download/GameDeckSetup.exe)** ·
**[Página](https://claudiocodea.github.io/GameDeck/)** · **[Probar la demo](https://claudiocodea.github.io/GameDeck/demo.html)** ·
**[Reportar una falla](https://github.com/ClaudioCodea/GameDeck/issues/new/choose)**

![Panel de GameDeck en un iPad](docs/img/panel.jpg)

| Menú del juego abierto | Historial de partidas | En el celular |
|---|---|---|
| ![Menú del juego](docs/img/juego.jpg) | ![Supervisión](docs/img/supervision.jpg) | ![Celular](docs/img/telefono.jpg) |

## Qué hace
- **FPS, 1 % y 0.1 % bajo y frametime** con PresentMon de Intel; **temperaturas, uso, red, ping, disco y watts**.
- **Tus juegos** de Steam, Xbox/Game Pass y Epic con portada, horas jugadas y aviso de actualizaciones; al jugar, un menú
  para minimizar, silenciar solo el juego, capturar, grabar o cerrarlo.
- **Supervisión:** tirones marcados, alertas de calor o VRAM llena y el **historial de partidas** para comparar.
- **Perfiles por juego** (ventiladores, plan de energía, audio, límite de la GPU) y un **perfil recomendado** según tu PC.
- **Botones propios:** atajos de teclado, programas, enlaces o **varios pasos**; audio, micrófono, Discord, Bluetooth,
  mandos y **lo que suena** (Spotify, navegador…).
- **Fuera de casa** con Tailscale, **varias PCs**, tema claro u oscuro, español e inglés.
- **Se actualiza solo** descargando únicamente los archivos que cambiaron. Opción de **recibir betas** en Ajustes.

## Instalar
1. Descarga y abre **GameDeckSetup.exe** (Windows 10/11 de 64 bits). Si sale "Windows protegió tu PC": *Más información →
   Ejecutar de todas formas* (el instalador todavía no tiene firma digital).
2. Al terminar se abre una página con un **QR**: escanéalo con el iPad o celular en el mismo Wi-Fi, o escribe el código en
   [Conectar](https://claudiocodea.github.io/GameDeck/conectar.html).
3. En Safari: *Compartir → Agregar a pantalla de inicio*.

Funciona con NVIDIA, AMD e Intel. Para la temperatura del CPU y los ventiladores, el instalador ofrece
[PawnIO](https://pawnio.eu) (controlador libre que usa LibreHardwareMonitor).

## Desarrollo
```
pip install -r requirements.txt
python app/server.py              # como administrador
python -m pytest tests            # pruebas (también corren solas en GitHub en cada cambio)
python scripts/build_demo.py      # genera docs/demo.html (el panel con datos de ejemplo)
```
- `app/` — servidor (Python) y panel web (`app/web/index.html`; traducción en `app/web/i18n.js`).
- `docs/` — página pública (GitHub Pages). `installer/` — instalador (Inno Setup). `tests/` — pruebas.
- **Publicar:** crea una versión `vX.Y.Z` en GitHub → Releases (con `-beta.N` para una beta). GitHub Actions corre las
  pruebas, compila, arma el instalador y los parches, y los sube a la versión.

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
¿Encontraste un problema de seguridad? Repórtalo en privado desde la pestaña *Security* del repositorio (o abre un *issue* sin dar los detalles y te contacto).

## Licencia
GameDeck es software libre bajo la [GNU GPL v3](LICENSE): puedes usarlo, estudiarlo,
modificarlo y compartirlo, siempre que tus versiones también se publiquen bajo GPLv3
con su código fuente. Los componentes de terceros conservan sus licencias
(ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
