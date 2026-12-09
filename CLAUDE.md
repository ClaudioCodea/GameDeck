# GameDeck — contexto para Claude

GameDeck es una app de Windows que convierte un iPad, tablet o celular en un tablero de la PC para jugar: muestra datos de hardware y funciona como botonera. El repositorio es público (ClaudioCodea/GameDeck) y tiene licencia GPLv3. El dueño es Demian. Su PC es un i9-10850K con una GTX 1650 y él usa la app desde un iPad.

## Reglas de trabajo
- Responde en español. Las notas de versión (Releases) van **en inglés**.
- **No** ejecutes suspender, apagar, reiniciar ni cerrar sesión: la sesión debe seguir abierta.
- Discord: no lo pruebes. Esas pruebas las hace Demian.
- Bluetooth: solo comprueba que se enciende y se apaga.
- El UAC (permisos de administrador) siempre lo acepta Demian. Nunca intentes saltarlo.
- **Nunca** escribas en el repositorio el PIN, el código de conexión ni datos de `%APPDATA%\GameDeck`: el repositorio es público. Si hace falta el PIN, léelo de `%APPDATA%\GameDeck\pin.txt` en la PC.
- No publiques una versión final sin que Demian lo pida. Las betas se publican como *prerelease* con la etiqueta `vX.Y.Z-beta.N`.
- Haz commits en `main` solo cuando se pida. Las pruebas deben pasar antes de cualquier commit.

## Estructura
- `app/server.py`: servidor HTTP (ThreadingHTTPServer, puerto 8080), rutas `/api/*` y la autoprueba `--autoprueba`.
- `app/seguridad.py`: PIN, bloqueos (5 intentos por IP; 30 fallos globales en 15 min), lista de Host permitidos (contra DNS rebinding) y revisión de Origin. Un POST que no sea JSON recibe 415. Las lecturas privadas exigen la cabecera `X-Pin`.
- `app/lhm.py` y `app/componentes.py`: sensores con LibreHardwareMonitor 0.9.6, que necesita el driver PawnIO. NVML se usa solo para NVIDIA; las demás gráficas van por LHM.
- `app/supervision.py`: FPS, tirones e historial de partidas (`historial.json`).
- `app/perfiles.py`: perfiles y el perfil recomendado según el hardware y el historial.
- `app/configuracion.py`: botones. Tipos: teclas, abrir, sistema y pasos (máximo 10 pasos).
- `app/actualizar.py`: autoactualización con parche zip y `manifest.json` (SHA-256), más el canal beta (`actualizaciones.json`).
- `app/medios.py`: lo que suena, vía winrt. `app/remoto.py`: detección de Tailscale.
- `app/web/`: el panel (`index.html`, ES2017 para iPads viejos), `bienvenida.html` e `i18n.js` (traducción al inglés del DOM).
- `docs/`: página pública (GitHub Pages), incluidas `conectar.html` y la demo.
- `installer/gamedeck.iss`: Inno Setup. Usa **UTF-8 con BOM y saltos de línea CRLF**; consérvalos.
- `tests/`: pytest con stubs en `conftest.py`. Node + acorn verifican que el JS sea ES2017.
- `PENDIENTES.md`: hoja de ruta y pruebas pendientes en la PC. Marca `[x]` al terminar cada punto.

## Comandos
- Pruebas: `pytest tests` (necesita `pip install pytest psutil` y `npm install acorn`).
- Correr desde el código: `python app/server.py`. Requiere administrador para sensores y ventiladores.
- Compilación: GitHub Actions (`build.yml`) se dispara al crear una etiqueta `v*` o a mano. Antes corre `pruebas.yml`, luego compila con PyInstaller (onedir, uac-admin), ejecuta la autoprueba, arma el instalador y genera los parches desde la versión anterior y desde la última estable.
- Datos del usuario: `%APPDATA%\GameDeck`.
