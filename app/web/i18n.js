// GameDeck en inglés: el panel está escrito en español y este archivo traduce lo que se ve
// (textos, placeholders, aria-label, title y avisos) cuando el dispositivo está en otro idioma.
// Los nombres de juegos, dispositivos y canciones no se tocan.
(function () {
  var pref = null;
  try { pref = localStorage.getItem('gdlang'); } catch (e) {}
  var nav = (navigator.languages && navigator.languages[0]) || navigator.language || 'es';
  var LANG = pref === 'es' || pref === 'en' ? pref : (/^es\b/i.test(nav) ? 'es' : 'en');
  window.GD_LANG = LANG;
  window.GD_LOCALE = LANG === 'es' ? 'es-MX' : 'en-US';
  document.documentElement.lang = LANG;
  if (LANG === 'es') { window.gdT = function (s) { return s; }; return; }

  var D = {
    // ---- general / barra superior
    'Conectando…': 'Connecting…', 'Conectado': 'Connected', 'Desconectado': 'Disconnected', 'En vivo': 'Live',
    'Sin conexión · reintentando': 'Offline · retrying', 'Sin conexión con la PC': 'No connection to the PC',
    'Demostración · no controla ninguna PC': 'Demo · not controlling any PC', 'Demostración · datos de ejemplo': 'Demo · sample data',
    'Mis PCs': 'My PCs', 'Secciones': 'Sections', 'Listo': 'Done', 'Cancelar': 'Cancel', 'Guardar': 'Save', 'Borrar': 'Delete',
    'Editar': 'Edit', 'Cambiar': 'Change', 'Renombrar': 'Rename', 'Abrir': 'Open', 'Cerrar': 'Close', 'Ahora no': 'Not now',
    'Nombre': 'Name', 'Icono': 'Icon', 'Qué hace': 'What it does', 'Auto': 'Auto', 'Automático': 'Automatic', 'Oscuro': 'Dark', 'Claro': 'Light',
    'Encendido': 'On', 'Apagado': 'Off', 'Libre': 'Free', 'En uso': 'In use', 'ahora': 'now', 'Uso': 'Usage', 'Temp.': 'Temp.',
    'No se pudo completar.': 'Could not complete.', 'Demasiados intentos, espera un momento': 'Too many attempts, wait a moment',
    'PIN incorrecto': 'Wrong PIN', 'Falta qué hace el botón': 'Choose what the button does',
    // ---- pestañas y grupos
    'Juegos': 'Games', 'Comunicación': 'Communication', 'Captura': 'Capture', 'Multimedia': 'Media', 'Sistema': 'System',
    'Conexiones': 'Connections', 'Componentes': 'Components', 'Supervisión': 'Monitoring', 'Ajustes': 'Settings',
    // ---- monitor
    'Escritorio': 'Desktop', 'Esperando un juego…': 'Waiting for a game…', 'Iniciando lector de FPS…': 'Starting FPS reader…',
    '1 % bajo': '1% low', '1% bajo': '1% low', '0.1 % bajo': '0.1% low', 'Frametime · últimos 10 s': 'Frametime · last 10 s',
    'Red ↓ / ↑': 'Network ↓ / ↑', 'Ping a internet': 'Internet ping', 'Disco lee / escribe': 'Disk read / write',
    'Consumo CPU / GPU': 'Power CPU / GPU', 'sin internet': 'no internet', 'Partida en curso': 'Match in progress',
    'Para ver FPS, GameDeck necesita permisos de administrador.': 'To show FPS, GameDeck needs administrator rights.',
    'PresentMon no arrancó. Reinicia GameDeck.': 'PresentMon did not start. Restart GameDeck.',
    'Falta PresentMon.exe en la carpeta.': 'PresentMon.exe is missing from the folder.',
    'Sin temperatura del CPU: revisa la página de bienvenida en la PC (puede faltar PawnIO).': 'No CPU temperature: check the welcome page on the PC (PawnIO may be missing).',
    // ---- PIN
    'Escribe el PIN de GameDeck: está en la página de bienvenida de tu PC (menú Inicio → GameDeck - Conectar iPad).': 'Enter your GameDeck PIN: it is on the welcome page on your PC (Start menu → GameDeck - Connect iPad).',
    // ---- juegos
    'Jugados recientemente': 'Recently played', 'Todos tus juegos': 'All your games', 'Ver todos los juegos': 'See all games',
    'Aún no hay juegos.': 'No games yet.', 'No encontré juegos de Steam, Xbox ni Epic.': 'No Steam, Xbox or Epic games found.',
    'Cerrar juego': 'Close game', 'Jugando ahora': 'Playing now', 'Tiempo': 'Time', 'Audio': 'Audio', 'Pantalla completa': 'Fullscreen',
    'Emparejado': 'Paired', 'Minimizar': 'Minimize', 'Forzar cierre': 'Force close', 'Traer al frente': 'Bring to front', 'Minimizar': 'Minimize',
    'Silenciar juego': 'Mute game', 'Volumen juego +': 'Game volume +', 'Volumen juego -': 'Game volume -', 'Volver al menú del juego': 'Back to the game menu',
    'El juego no respondió. Usa “Forzar cierre”.': 'The game did not respond. Use “Force close”.',
    'Actualización pendiente': 'Update pending', 'Juego oculto': 'Game hidden', 'Juego visible': 'Game visible',
    'Juego encontrado en tu PC (se muestra u oculta en la lista de juegos)': 'Game found on your PC (shown or hidden in the games list)',
    'Aún no hay botones tuyos en este grupo.': 'You have no buttons in this group yet.',
    // ---- multimedia
    'No suena nada': 'Nothing playing', 'Pon música en Spotify, el navegador o el reproductor de Windows.': 'Play music in Spotify, the browser or the Windows media player.',
    'Anterior': 'Previous', 'Siguiente': 'Next', 'Reproducir o pausar': 'Play or pause', 'Reproducir / pausar': 'Play / pause',
    'Sin título': 'Untitled', 'Volumen +': 'Volume +', 'Volumen -': 'Volume -', 'Silenciar': 'Mute', 'Silencio': 'Mute', 'Pausa': 'Pause',
    'siguiente canción': 'next song', 'canción anterior': 'previous song',
    // ---- comunicación / conexiones
    'Micrófono': 'Microphone', 'Volumen del micrófono': 'Microphone volume', 'Silenciar micrófono': 'Mute microphone',
    'Subir micrófono': 'Mic volume up', 'Bajar micrófono': 'Mic volume down', 'Micrófono +': 'Mic +', 'Micrófono -': 'Mic -',
    'Micrófono cambiado': 'Microphone changed', 'Silenciar Discord': 'Mute Discord', 'Ensordecer Discord': 'Deafen Discord', 'Abrir Discord': 'Open Discord',
    'No encontré micrófonos.': 'No microphones found.', 'No encontré salidas de audio.': 'No audio outputs found.',
    'Salida de audio': 'Audio output', 'Leyendo…': 'Reading…', 'Bluetooth de la PC': 'PC Bluetooth', 'Encender o apagar Bluetooth': 'Turn Bluetooth on or off',
    'Mandos': 'Controllers', 'Sin datos de mandos.': 'No controller data.', 'Con cable': 'Wired', 'Desconectar': 'Disconnect',
    'Batería llena': 'Battery full', 'Batería media': 'Battery medium', 'Batería baja': 'Battery low', 'Batería crítica': 'Battery critical',
    'Para cambiar de mando, desconecta el actual y enciende el otro con el botón Xbox: se conecta solo si ya está emparejado.': 'To switch controllers, disconnect the current one and turn on the other with the Xbox button: it connects automatically if already paired.',
    // ---- captura
    'Grabar / detener': 'Record / stop', 'Guardar últimos 30 s': 'Save last 30 s', 'Mis capturas': 'My screenshots', 'Mis clips': 'My clips',
    // ---- sistema
    'Suspender': 'Sleep', 'Apagar': 'Shut down', 'Bloquear': 'Lock', 'Bloquear la PC': 'Lock the PC', 'Admin. tareas': 'Task Manager',
    'Navegador': 'Browser', 'Descargas': 'Downloads',
    // ---- componentes
    'Ventiladores': 'Fans', 'Modo de ventiladores': 'Fan mode', 'Silencioso': 'Quiet', 'Máximo': 'Max', 'Control manual': 'Manual control',
    'Ventilador de la GPU': 'GPU fan', 'en automático': 'automatic', 'en manual': 'manual',
    'Tu tarjeta no permite controlar este ventilador por software; se maneja sola.': 'Your card does not allow software control of this fan; it runs on its own.',
    'Tu equipo no deja controlar sus ventiladores desde GameDeck (es normal en laptops y en algunas tarjetas madre). Se manejan solos.': 'Your computer does not allow fan control from GameDeck (normal on laptops and some motherboards). They run on their own.',
    'Para ver y mover los ventiladores del CPU y la tarjeta madre falta instalar': 'To see and control the CPU and motherboard fans, install',
    'en la PC (pawnio.eu). Después reinicia la PC.': 'on the PC (pawnio.eu), then restart it.',
    'Discos': 'Disks', 'Un disco casi lleno puede causar tirones y fallas al actualizar juegos: deja al menos un 10 % libre.': 'An almost full disk can cause stutters and failed game updates: keep at least 10% free.',
    'Plan de energía de Windows': 'Windows power plan', 'Plan de energía': 'Power plan', 'Plan de energía cambiado': 'Power plan changed',
    'Equilibrado': 'Balanced', 'Alto rendimiento': 'High performance', 'Economizador': 'Power saver', 'Máximo rendimiento': 'Ultimate performance', 'Sin planes.': 'No plans.',
    'Límite de energía de la GPU': 'GPU power limit', 'Límite de energía GPU': 'GPU power limit', 'Límite de energía original': 'Original power limit',
    'Cambiar límite de la GPU': 'Change GPU limit', 'Límite guardado': 'Limit saved',
    // ---- supervisión
    'Leyendo supervisión…': 'Reading monitoring…', 'Alertas': 'Alerts', 'Sin alertas en los últimos 15 minutos.': 'No alerts in the last 15 minutes.',
    'Alertas: cuándo avisarme': 'Alerts: when to notify me', 'Avisos activados': 'Alerts on', 'Avisar tirones': 'Warn about stutters',
    'Avisar ráfagas de tirones': 'Warn about bursts of stutters', 'Límite CPU': 'CPU limit', 'Límite GPU': 'GPU limit', 'Límite VRAM': 'VRAM limit',
    'También se avisa cuando la GPU o el CPU bajan su velocidad por calor. Las alertas se repiten como máximo cada 2 minutos.': 'You are also notified when the GPU or CPU slows down from heat. Alerts repeat at most every 2 minutes.',
    'Borrar todo ahora': 'Delete everything now', 'Supervisión borrada': 'Monitoring deleted', 'Tirones': 'Stutters', 'Temperaturas': 'Temperatures', 'Temperaturas ·': 'Temperatures ·', 'y': 'and',
    'Frametime': 'Frametime', 'ms (más alto = peor)': 'ms (higher = worse)', '°C · líneas punteadas: tus límites': '°C · dotted lines: your limits',
    'Peor frametime de cada segundo (ms) · en rojo los segundos con tirones': 'Worst frametime per second (ms) · seconds with stutters in red',
    'FPS (línea gruesa) · 1 % bajo (azul)': 'FPS (thick line) · 1% low (blue)', 'Partidas terminadas': 'Finished matches',
    'Cuando cierres un juego verás aquí su resumen.': 'When you close a game you will see its summary here.',
    'Resumen de la partida': 'Match summary', 'FPS durante la partida': 'FPS during the match', 'FPS promedio': 'Average FPS',
    'CPU máx.': 'CPU max', 'GPU máx.': 'GPU max', 'VRAM máx.': 'VRAM max', 'CPU/GPU máx.': 'CPU/GPU max', 'tirones': 'stutters', 'partida': 'match',
    'Ver en Supervisión': 'View in Monitoring', 'Historial de partidas': 'Match history', 'Borrar historial de este juego': 'Delete this game\'s history',
    'Cuando termines una partida de más de 1 minuto, su resumen quedará aquí para compararla con las siguientes.': 'When you finish a match longer than 1 minute, its summary will be kept here to compare with the next ones.',
    'Demostración: historial borrado': 'Demo: history deleted', 'Historial borrado': 'History deleted', '· en pausa': '· paused', '· estable': '· stable', '· nueva': '· new',
    'Últimos 15 minutos de tu PC: las gráficas y alertas se borran solas después de 15 minutos. El resumen de cada partida se guarda en el historial.': 'Last 15 minutes of your PC: charts and alerts delete themselves after 15 minutes. Each match summary is kept in the history.',
    // ---- perfiles
    'Perfiles por juego': 'Per-game profiles', 'Perfil del juego': 'Game profile', 'Sin perfil': 'No profile', 'Guardar perfil': 'Save profile',
    'No cambiar': 'Don\'t change', 'Ventiladores automáticos': 'Automatic fans', 'Ventiladores silenciosos': 'Quiet fans', 'Ventiladores al máximo': 'Fans at max',
    'Se aplica solo al abrir el juego. Al cerrarlo, tu PC regresa a como estaba.': 'Applied only when the game opens. When it closes, your PC goes back to how it was.',
    'Al abrir un juego se aplican sus ventiladores, plan de energía, salida de audio y límite de la GPU. Al cerrarlo, todo regresa como estaba.': 'When a game opens, its fans, power plan, audio output and GPU limit are applied. When it closes, everything goes back.',
    '✨ Recomendar según mi PC': '✨ Recommend for my PC', 'Ya lo llené abajo: revísalo y toca Guardar perfil.': 'I filled it in below: check it and tap Save profile.',
    'No pude preparar la recomendación': 'Could not prepare the recommendation', 'No pude leer los perfiles': 'Could not read the profiles',
    'Este juego no tiene perfil. Puedo recomendarte uno según tu PC y esta partida.': 'This game has no profile. I can recommend one for your PC and this match.',
    '✨ Perfil recomendado': '✨ Recommended profile', 'Perfil guardado': 'Profile saved', 'Perfil borrado': 'Profile deleted',
    // ---- ajustes
    'Cargando ajustes…': 'Loading settings…', 'Botones del panel': 'Panel buttons', 'Editar botones': 'Edit buttons',
    'Crea, cambia, ordena o borra botones y grupos: atajos de teclado, programas, enlaces o acciones del sistema.': 'Create, change, reorder or delete buttons and groups: keyboard shortcuts, programs, links or system actions.',
    'Juegos encontrados en tu PC': 'Games found on your PC', 'Buscar juegos de nuevo': 'Search for games again', 'Búsqueda terminada': 'Search finished',
    'Apaga los que no quieras ver en la pestaña Juegos. Los juegos nuevos se agregan solos al iniciar el programa.': 'Turn off the ones you don\'t want in the Games tab. New games are added automatically when the program starts.',
    'Actualizaciones': 'Updates', 'Versión instalada': 'Installed version', 'Buscar ahora': 'Check now', 'Actualizar ahora': 'Update now',
    'Buscar actualizaciones solo (cada 6 horas)': 'Check for updates automatically (every 6 hours)', 'Buscar actualizaciones automáticamente': 'Check for updates automatically',
    'Tienes la versión más nueva.': 'You have the latest version.', 'Recibir versiones beta': 'Get beta versions', 'Guardado': 'Saved',
    'Las betas traen lo nuevo antes, pero pueden tener fallas. Si la desactivas, te quedas en tu versión hasta que salga la siguiente estable.': 'Betas bring new features earlier but may have bugs. If you turn it off, you stay on your version until the next stable one is released.', 'Todavía no se ha revisado.': 'Not checked yet.', 'Hay una versión nueva.': 'There is a new version.',
    'Hay una versión nueva de GameDeck:': 'There is a new version of GameDeck:', 'Ver novedades': 'What\'s new', 'Ir a la descarga': 'Go to download',
    'Solo se descargan los archivos que cambiaron': 'Only the files that changed are downloaded', 'Actualización iniciada': 'Update started',
    'Actualizando… el panel se reconectará solo': 'Updating… the panel will reconnect by itself', 'Instalando… GameDeck se reiniciará en unos segundos.': 'Installing… GameDeck will restart in a few seconds.',
    'Demostración: aquí se descargaría y reiniciaría GameDeck': 'Demo: GameDeck would download and restart here',
    'Fuera de casa': 'Away from home', 'GameDeck nunca se abre a internet. Para usarlo lejos de casa:': 'GameDeck is never exposed to the internet. To use it away from home:',
    'Descargar Tailscale': 'Download Tailscale',
    'Escribe el código en la página Conectar o abre la dirección y agrégala a tu pantalla de inicio. No se abre ningún puerto de tu router.': 'Enter the code on the Connect page, or open the address and add it to your home screen. No router ports are opened.',
    'Tablero en este dispositivo': 'Dashboard on this device', 'Elige qué tarjetas ver junto a los botones. Se guarda solo en este dispositivo.': 'Choose which cards to show next to the buttons. Saved only on this device.',
    'FPS y frametime': 'FPS and frametime', 'RAM y VRAM': 'RAM and VRAM', 'Red, ping, disco y consumo': 'Network, ping, disk and power',
    'Apariencia en este dispositivo': 'Appearance on this device', 'Automático sigue el modo claro u oscuro de tu iPad o celular.': 'Automatic follows the light or dark mode of your iPad or phone.',
    'Idioma en este dispositivo': 'Language on this device', 'Automático usa el idioma de tu iPad o celular.': 'Automatic uses the language of your iPad or phone.',
    'Seguridad': 'Security', 'Sin avisos de seguridad.': 'No security alerts.', 'Cambiar PIN': 'Change PIN', '¿Cambiar el PIN?': 'Change the PIN?',
    'GameDeck solo responde a tu red local. Los botones y los datos de tus programas piden el PIN; tras varios intentos equivocados se bloquea un rato. Si compartiste tu código o tu PIN, cámbialo: los demás dispositivos tendrán que escribir el nuevo.': 'GameDeck only answers your local network. Buttons and your program data require the PIN; after several wrong attempts it locks for a while. If you shared your code or PIN, change it: other devices will have to enter the new one.',
    'Se generará uno nuevo al azar. Los otros dispositivos conectados tendrán que escribirlo.': 'A new random one will be generated. Other connected devices will have to enter it.',
    'Tu PIN nuevo': 'Your new PIN', 'No se pudo cambiar el PIN': 'Could not change the PIN', 'Demostración: aquí se generaría un PIN nuevo': 'Demo: a new PIN would be generated here',
    'Este dispositivo ya lo guardó. En los demás, escríbelo cuando lo pidan, o vuelve a escanear el QR de la PC (menú Inicio → GameDeck - Conectar iPad).': 'This device already saved it. On the others, enter it when asked, or scan the QR code on the PC again (Start menu → GameDeck - Connect iPad).',
    'PIN cambiado.': 'PIN changed.',
    'Todo lo que se hace con el PIN (botones, cambios, intentos equivocados y dispositivos nuevos) queda en el registro de actividad:': 'Everything done with the PIN (buttons, changes, wrong attempts and new devices) is kept in the activity log:',
    'Todo lo que se hace con el PIN (botones, cambios, intentos equivocados y dispositivos nuevos) queda en el registro de actividad, en la carpeta de datos de GameDeck.': 'Everything done with the PIN (buttons, changes, wrong attempts and new devices) is kept in the activity log, in the GameDeck data folder.', 'Acerca de': 'About',
    // ---- editor
    'Editar botón': 'Edit button', 'Nuevo botón': 'New button', '+ Agregar botón': '+ Add button', '+ Grupo': '+ Group', 'Nuevo grupo': 'New group',
    'Nuevo nombre': 'New name', 'Renombrar grupo': 'Rename group', 'Borrar grupo': 'Delete group', 'Ponle nombre al grupo': 'Name the group',
    'Ponle un nombre al botón': 'Name the button', 'Botón guardado': 'Button saved', 'Botón borrado': 'Button deleted', 'Botón movido': 'Button moved',
    'Mover grupo a la izquierda': 'Move group left', 'Mover grupo a la derecha': 'Move group right',
    'Teclas': 'Keys', 'Varios pasos': 'Several steps', 'Atajo de teclado': 'Keyboard shortcut', 'Abrir programa, carpeta o enlace': 'Open a program, folder or link',
    'Acción del sistema': 'System action', 'Pasos, uno por línea': 'Steps, one per line', 'Carpeta del juego (opcional)': 'Game folder (optional)',
    'Pedir tocar dos veces (para evitar accidentes)': 'Require a double tap (to avoid accidents)', 'Pedir confirmación': 'Ask for confirmation',
    'Suspender y Apagar siempre piden tocar dos veces.': 'Sleep and Shut down always require a double tap.',
    'Un programa (.exe), un acceso directo, una carpeta, un enlace web o de una app (steam://, discord://).': 'A program (.exe), a shortcut, a folder, a web link or an app link (steam://, discord://).',
    'Hasta 10 pasos, se hacen en orden. Cada línea empieza con teclas:, abrir:, sistema: o esperar: (segundos). Ejemplo: abrir Discord, esperar 3 segundos y silenciar el micrófono.': 'Up to 10 steps, done in order. Each line starts with teclas: (keys), abrir: (open), sistema: (system) or esperar: (wait, seconds). Example: open Discord, wait 3 seconds and mute the mic.',
    'C:\\Juegos\\juego.exe, una carpeta o https://…': 'C:\\Games\\game.exe, a folder or https://…',
    'En Juegos puedes agregar tus propios accesos (por ejemplo, un juego con mods). Si pones su carpeta, GameDeck sabrá cuándo está abierto.': 'In Games you can add your own shortcuts (for example, a modded game). If you set its folder, GameDeck will know when it is open.',
    '(no hace nada)': '(does nothing)',
    'D:\\SteamLibrary\\steamapps\\common\\Juego': 'D:\\SteamLibrary\\steamapps\\common\\Game',
    'Une las teclas con +. Puedes usar ctrl, shift, alt, win, f1 a f24, letras, números, esc, tab, enter, espacio, flechas (arriba, abajo, izquierda, derecha) y teclas multimedia.': 'Join keys with +. You can use ctrl, shift, alt, win, f1 to f24, letters, numbers, esc, tab, enter, espacio (space), flechas (arrows: arriba, abajo, izquierda, derecha) and media keys.',
    'Nueva gráfica de temperaturas por núcleo': 'New per-core temperature chart', 'Corrige el aviso de tirones en juegos a más de 240 FPS': 'Fixes the stutter alert in games above 240 FPS', 'Mejoras en el editor de botones': 'Button editor improvements',
    // ---- página de bienvenida (en la PC)
    'GameDeck está listo': 'GameDeck is ready', 'GameDeck - Conectar iPad': 'GameDeck - Connect iPad', '1. Abre el panel en tu iPad o celular': '1. Open the panel on your iPad or phone',
    'PIN de los botones:': 'Button PIN:', 'Código de conexión': 'Connection code', 'Escríbelo en': 'Enter it at',
    'Conecta el iPad a la': 'Connect the iPad to the', 'misma red Wi-Fi': 'same Wi-Fi network', 'que esta PC.': 'as this PC.',
    'Abre la': 'Open the', 'Cámara': 'Camera', 'del iPad y apunta al código QR, o escribe el código de conexión en la página de GameDeck.': 'on the iPad and point it at the QR code, or enter the connection code on the GameDeck page.',
    'Toca': 'Tap', 'Compartir → Agregar a pantalla de inicio': 'Share → Add to Home Screen', 'para tenerlo como app.': 'to keep it as an app.',
    '2. Revisión de tu PC': '2. Your PC check', '3. Fuera de casa (opcional)': '3. Away from home (optional)', 'Aclaraciones': 'FAQ',
    'Permisos de administrador': 'Administrator rights', 'Listo.': 'Ready.',
    'Sin permisos no hay FPS ni sensores. Cierra GameDeck y ábrelo con clic derecho → Ejecutar como administrador.': 'Without them there are no FPS or sensors. Close GameDeck and open it with right-click → Run as administrator.',
    'Sensores de temperatura': 'Temperature sensors', 'Falta': 'Missing:', ', el controlador para leer la temperatura del CPU y mover ventiladores. Instálalo desde': ', the driver to read CPU temperature and control fans. Install it from', 'y reinicia la PC.': 'and restart the PC.',
    'Todavía no hay lecturas. Si sigue así en un minuto, reinicia la PC (el controlador PawnIO a veces lo necesita).': 'No readings yet. If it stays like this for a minute, restart the PC (the PawnIO driver sometimes needs it).',
    'Medición de FPS (PresentMon)': 'FPS measurement (PresentMon)', 'Listo: abre un juego y verás sus FPS.': 'Ready: open a game and you will see its FPS.',
    'No se pueden medir FPS (falta PresentMon o permisos).': 'FPS cannot be measured (PresentMon or permissions missing).',
    'Firewall de Windows': 'Windows Firewall', 'Red pública': 'Public network',
    'Regla “GameDeck” creada: tu iPad puede conectarse en redes privadas (tu casa) y por Tailscale. En redes públicas queda cerrado para protegerte.': '“GameDeck” rule created: your iPad can connect on private networks (your home) and through Tailscale. On public networks it stays closed to protect you.',
    'El QR, el código y el PIN abren tu PC: no los publiques en capturas (Reddit, Discord…). Si ya lo hiciste, cambia el PIN en Ajustes → Seguridad.': 'The QR, the code and the PIN open your PC: do not post screenshots of them (Reddit, Discord…). If you already did, change the PIN in Settings → Security.',
    'Escribe el PIN de tu PC': 'Enter your PC PIN', 'Demasiados intentos · espera un momento': 'Too many attempts · wait a moment',
    'Actualización fallida': 'Update failed',
    'Regla “GameDeck” creada: tu iPad puede conectarse.': '“GameDeck” rule created: your iPad can connect.',
    'No se creó la regla; el iPad no podrá conectarse. Abre GameDeck como administrador.': 'The rule was not created; the iPad will not be able to connect. Open GameDeck as administrator.',
    'Iniciar con Windows': 'Start with Windows', 'Desactivado (así lo elegiste). Tendrás que abrir GameDeck a mano.': 'Off (your choice). You will have to open GameDeck yourself.',
    'Listo: se abre solo al iniciar sesión.': 'Ready: it opens by itself when you sign in.', 'Configurándose… recarga esta página en unos segundos.': 'Setting up… reload this page in a few seconds.',
    'Xbox Game Bar (para grabar)': 'Xbox Game Bar (for recording)', 'Instalada.': 'Installed.', 'No está instalada: los botones de grabar no funcionarán.': 'Not installed: the record buttons will not work.',
    'Instalarla gratis desde Microsoft Store': 'Install it free from the Microsoft Store', 'Juegos encontrados': 'Games found',
    'No encontré juegos. Puedes buscar de nuevo en la pestaña Ajustes del panel.': 'No games found. You can search again in the panel\'s Settings tab.',
    'Tailscale está activo en esta PC. Desde tu iPad, con Tailscale encendido, abre': 'Tailscale is active on this PC. On your iPad, with Tailscale on, open',
    'o escribe el código': 'or enter the code', 'en la página Conectar. Funciona desde cualquier lugar, sin abrir puertos de tu router.': 'on the Connect page. It works from anywhere, without opening router ports.',
    'GameDeck nunca se abre a internet. Para usarlo lejos de casa instala': 'GameDeck is never exposed to the internet. To use it away from home install',
    '(gratis) en esta PC y en tu iPad con la misma cuenta: crea una red privada cifrada solo entre tus dispositivos. Cuando esté activo, aquí verás tu dirección y código para usar fuera de casa.': '(free) on this PC and your iPad with the same account: it creates an encrypted private network only between your devices. Once active, your away-from-home address and code will appear here.',
    '¿Por qué pide permisos de administrador?': 'Why does it ask for administrator rights?',
    'Windows solo deja leer los FPS de los juegos (con PresentMon, de Intel) y los sensores de temperatura y ventiladores (con LibreHardwareMonitor) a programas con permisos de administrador. GameDeck no los usa para nada más.': 'Windows only lets programs with administrator rights read game FPS (with Intel\'s PresentMon) and temperature and fan sensors (with LibreHardwareMonitor). GameDeck uses them for nothing else.',
    '¿Qué es la tarea "GameDeck" que aparece en el Programador de tareas?': 'What is the "GameDeck" task in Task Scheduler?',
    'Es la que abre GameDeck al iniciar sesión, ya con permisos y sin preguntarte cada vez. Si no la quieres, desinstala y vuelve a instalar sin marcar "Iniciar con Windows".': 'It opens GameDeck when you sign in, with permissions and without asking you every time. If you don\'t want it, uninstall and reinstall without checking "Start with Windows".',
    '¿Qué hace con el firewall?': 'What does it do with the firewall?',
    'Agrega una regla llamada "GameDeck" que permite conexiones al puerto 8080 para que tu iPad llegue al panel. GameDeck además rechaza cualquier conexión que no venga de tu red local, y los botones piden el PIN.': 'It adds a rule called "GameDeck" that allows connections to port 8080 so your iPad can reach the panel. GameDeck also rejects any connection that does not come from your local network, and the buttons require the PIN.',
    '¿Para qué necesito Xbox Game Bar?': 'Why do I need Xbox Game Bar?',
    'Los botones Grabar, Guardar últimos 30 s y Game Bar usan la grabación de Windows, que es Xbox Game Bar. Es gratis y viene con Windows, pero algunas PC la tienen desinstalada. Para "Guardar últimos 30 s" además activa en Windows: Configuración → Juegos → Capturas → Grabar lo que ha sucedido.': 'The Record, Save last 30 s and Game Bar buttons use Windows recording, which is Xbox Game Bar. It is free and comes with Windows, but some PCs have it uninstalled. For "Save last 30 s" also turn on in Windows: Settings → Gaming → Captures → Record what happened.',
    'Windows dijo "Windows protegió tu PC"': 'Windows said "Windows protected your PC"',
    'Pasa con programas nuevos que todavía no tienen firma digital. El código de GameDeck es abierto y lo puedes revisar en GitHub.': 'It happens with new programs that do not have a digital signature yet. GameDeck\'s code is open and you can review it on GitHub.',
    'Un juego no se cierra con el botón Cerrar': 'A game does not close with the Close button',
    'Algunos juegos ignoran la orden normal de cierre. Usa "Forzar cierre" en el menú del juego.': 'Some games ignore the normal close command. Use "Force close" in the game menu.',
    '¿GameDeck manda mis datos a algún lado?': 'Does GameDeck send my data anywhere?',
    'No. Tus datos se quedan en tu red. Solo se conecta a internet para descargar las portadas de Steam, revisar en GitHub si hay una versión nueva y medir el ping (abre una conexión con Cloudflare o Google sin mandar nada).': 'No. Your data stays on your network. It only connects to the internet to download Steam covers, check GitHub for a new version and measure ping (it opens a connection to Cloudflare or Google without sending anything).',
    // ---- errores del servidor que llegan como aviso
    'Intel Core i9 (ejemplo)': 'Intel Core i9 (sample)', 'PIN guardado': 'PIN saved', 'perfil guardado': 'profile saved',
    'No hay ningún micrófono conectado': 'No microphone is connected', 'Windows no cambió el Bluetooth. Inténtalo desde la configuración de Windows.': 'Windows did not change Bluetooth. Try from Windows settings.',
    'el botón no tiene ninguna acción': 'the button has no action', 'elige qué hace el botón': 'choose what the button does',
    'esa acción del sistema no existe': 'that system action does not exist', 'escribe al menos un paso': 'write at least one step',
    'escribe de 1 a 5 teclas, por ejemplo ctrl+shift+m': 'enter 1 to 5 keys, for example ctrl+shift+m', 'de 1 a 5 teclas, por ejemplo ctrl+shift+m': '1 to 5 keys, for example ctrl+shift+m',
    'escribe qué abrir: un programa, una carpeta o un enlace': 'enter what to open: a program, a folder or a link', 'escribe qué abrir': 'enter what to open',
    'ese botón ya no existe': 'that button no longer exists', 'ese dispositivo ya no está disponible': 'that device is no longer available',
    'ese grupo ya no existe': 'that group no longer exists', 'ese icono no existe': 'that icon does not exist', 'ese juego no está en la lista': 'that game is not in the list',
    'ese plan no existe': 'that plan does not exist', 'ese ventilador no existe': 'that fan does not exist',
    'este grupo es especial y no se puede borrar': 'this group is special and cannot be deleted',
    'este ventilador no se puede controlar en tu tarjeta': 'this fan cannot be controlled on your card',
    'el juego todavía no tiene audio activo': 'the game has no active audio yet', 'no encontré la ventana del juego': 'could not find the game window',
    'no hay ningún juego abierto': 'no game is open', 'no hay una actualización pendiente': 'no update pending',
    'los juegos encontrados se ocultan o muestran en la lista de juegos': 'games found on your PC are shown or hidden in the games list',
    'ponle nombre al grupo': 'name the group', 'ponle un nombre al botón': 'name the button',
    'el parche no es para tu versión': 'the patch is not for your version', 'el instalador llegó dañado; no se instaló nada': 'the installer arrived damaged; nothing was installed',
    'descarga la versión nueva desde la página de GameDeck': 'download the new version from the GameDeck page',
    'acción del sistema no válida en pasos': 'system action not allowed in steps', 'empieza con teclas:, abrir:, sistema: o esperar:': 'start with teclas:, abrir:, sistema: or esperar:',
    'escribe los segundos, por ejemplo esperar: 2': 'enter the seconds, for example esperar: 2',
    'Xbox Game Bar no está instalada. Instálala gratis desde Microsoft Store para grabar.': 'Xbox Game Bar is not installed. Install it free from the Microsoft Store to record.',
    'LibreHardwareMonitor no responde': 'LibreHardwareMonitor is not responding',
    // ---- seguridad (mensajes del servidor)
    'Muchos intentos con PIN equivocado desde tu red: bloqueado 15 min.': 'Many wrong-PIN attempts from your network: locked for 15 min.',
    'Muchos intentos con PIN equivocado desde tu red: bloqueado 15 min (tus dispositivos conocidos siguen entrando).': 'Many wrong-PIN attempts from your network: locked for 15 min (your known devices can still get in).',
    'solo se permite desde tu red local': 'only allowed from your local network', 'origen no permitido': 'origin not allowed',
    // ---- recomendación (mensajes del servidor)
    'Tu laptop está usando la batería: conviene el plan equilibrado y jugar conectado al cargador para tener todo el rendimiento.': 'Your laptop is on battery: the balanced plan is better, and play plugged in for full performance.',
    'Tu PC solo tiene el plan equilibrado (normal en equipos recientes); Windows ya sube el rendimiento solo al jugar.': 'Your PC only has the balanced plan (normal on recent computers); Windows raises performance by itself when gaming.',
    'Ventiladores automáticos por ahora: cuando juegues una partida veré qué tan caliente se pone y lo ajustaré.': 'Automatic fans for now: once you play a match I will see how hot it gets and adjust.',
    'Los ventiladores de tu laptop se manejan solos; si se calienta, úsala sobre una superficie dura o con una base con ventilador.': 'Your laptop fans run on their own; if it gets hot, use it on a hard surface or a cooling pad.',
    'Este juego tiene tirones frecuentes en tu PC: suele ayudar bajar la calidad de texturas o de sombras dentro del juego.': 'This game stutters often on your PC: lowering texture or shadow quality in the game usually helps.',
    'La recomendación mejora cuando hay partidas en el historial de este juego.': 'The recommendation improves once this game has matches in the history.'
  };

  // Textos con datos (números, nombres): [expresión, traducción con $1, $2…]
  var P = [
    [/^(\d+) juegos encontrados en tu PC no aparecen aquí: se muestran u ocultan en Ajustes → Juegos encontrados\.$/, '$1 games found on your PC are not shown here: show or hide them in Settings → Games found on your PC.'],
    [/^Consumo actual (.+) · original (\d+) W\.$/, 'Current draw $1 · original $2 W.'],
    [/^(.+) de (.+) GB · (\d+) %$/, '$1 of $2 GB · $3 %'],
    [/^(\d+(?:\.\d+)?) % ahora$/, '$1 % now'], [/^(\d+(?:\.\d+)?) % ahora · detenido en reposo$/, '$1 % now · stopped at idle'],
    [/^(\d+) tirones en los últimos 10 segundos\.$/, '$1 stutters in the last 10 seconds.'],
    [/^hace (\d+) min$/, '$1 min ago'], [/^hace (\d+)$/, '$1 ago'], [/^(.+) · hace (\d+) min$/, '$1 · $2 min ago'],
    [/^(.+) · terminó (.+)$/, '$1 · ended $2'], [/^Se borra a las (.+)$/, 'Deleted at $1'],
    [/^Actualizando (\d+) %$/, 'Updating $1 %'], [/^Actualización en pausa(.*)$/, 'Update paused$1'],
    [/^(CPU|GPU) a (\d+) °C \(tu límite: (\d+) °C\)$/, '$1 at $2 °C (your limit: $3 °C)'],
    [/^VRAM casi llena: (\d+) % en uso\. Baja la calidad de texturas si notas tirones\.$/, 'VRAM almost full: $1 % in use. Lower texture quality if you notice stutters.'],
    [/^(.+) bajó su velocidad por calor\.?$/, '$1 slowed down from heat.'],
    [/^Alertas \((\d+)\)$/, 'Alerts ($1)'], [/^FPS · las marcas rojas son tirones \((\d+)\)$/, 'FPS · red marks are stutters ($1)'],
    [/^(.+): (\d+) partidas? · mejor promedio (.+) FPS\. Las flechas comparan con la partida anterior\.$/, function (m, g, n, f) { return g + ': ' + n + ' match' + (n === '1' ? '' : 'es') + ' · best average ' + f + ' FPS. Arrows compare with the previous match.'; }],
    [/^· (\d+) tirón$/, '· $1 stutter'], [/^· (\d+) tirones$/, '· $1 stutters'],
    [/^Mostrar (.+)$/, function (m, x) { return 'Show ' + tr(x); }],
    [/^Velocidad de Ventilador (\d+)$/, 'Fan $1 speed'], [/^Ventilador (\d+)$/, 'Fan $1'],
    [/^Ventiladores · CPU (.+) °C · GPU (.+) °C$/, 'Fans · CPU $1 °C · GPU $2 °C'],
    [/^Por seguridad: mínimo (\d+)% en manual\. Si el CPU llega a (\d+) °C o la GPU a (\d+) °C, todo regresa a automático; también al cerrar GameDeck\.$/, 'For safety: at least $1% in manual. If the CPU reaches $2 °C or the GPU $3 °C, everything goes back to automatic; also when GameDeck closes.'],
    [/^GameDeck (.+)\. El PIN también está en el archivo pin\.txt, en la carpeta de datos de GameDeck\.$/, 'GameDeck $1. The PIN is also in the pin.txt file, in the GameDeck data folder.'],
    [/^GameDeck se actualizó a la versión (.+)$/, 'GameDeck was updated to version $1'],
    [/^Solo se descargan los archivos que cambiaron \((.+)\)\. Tus botones, PIN y perfiles se conservan\.$/, 'Only the files that changed are downloaded ($1). Your buttons, PIN and profiles are kept.'],
    [/^Tailscale está activo en tu PC(.*)\. Desde cualquier lugar, con Tailscale encendido en este dispositivo:$/, 'Tailscale is active on your PC$1. From anywhere, with Tailscale on in this device:'],
    [/^Dirección: ([^\n]*)\nCódigo: (.*)$/, 'Address: $1\nCode: $2'],
    [/^1\. Instala Tailscale \(gratis\) en tu PC y en este dispositivo\.\n2\. Entra con la misma cuenta en los dos\.\n3\. Vuelve aquí: aparecerán tu dirección y tu código para fuera de casa\.$/, '1. Install Tailscale (free) on your PC and on this device.\n2. Sign in with the same account on both.\n3. Come back here: your away-from-home address and code will appear.'],
    [/^Demasiados intentos\. Espera (\d+) s\.$/, 'Too many attempts. Wait $1 s.'],
    [/^Demasiados intentos con PIN equivocado en tu red\. Espera (\d+) s\.$/, 'Too many wrong-PIN attempts on your network. Wait $1 s.'],
    [/^(\d+) intentos con PIN equivocado desde (.+)\.$/, '$1 wrong-PIN attempts from $2.'],
    [/^Demostración: (.+)$/, function (m, x) { return 'Demo: ' + tr(x); }],
    [/^Plan «(.+)»: evita que Windows baje la velocidad del CPU a media partida\.$/, function (m, x) { return '“' + tr(x) + '” plan: keeps Windows from slowing the CPU mid-match.'; }],
    [/^En tus partidas llegó a (\d+) °C: con los ventiladores al máximo se mantiene más fresco y no baja su velocidad por calor\.$/, 'It reached $1 °C in your matches: with fans at max it stays cooler and does not slow down from heat.'],
    [/^Este juego no pasa de (\d+) °C en tu PC: puedes jugar con los ventiladores en silencio\.$/, 'This game stays under $1 °C on your PC: you can play with quiet fans.'],
    [/^Temperaturas normales \((\d+) °C como máximo\): los ventiladores automáticos bastan\.$/, 'Normal temperatures ($1 °C at most): automatic fans are enough.'],
    [/^La GPU llegó a (\d+) °C: bajar su límite a (\d+) W \(de (\d+) W\) la enfría bastante perdiendo muy poco rendimiento\.$/, 'The GPU reached $1 °C: lowering its limit to $2 W (from $3 W) cools it a lot for very little performance.'],
    [/^La GPU con su límite original \((\d+) W\): rinde al máximo sin calentarse de más\.$/, 'GPU at its original limit ($1 W): full performance without overheating.'],
    [/^Tu PC tiene (\d+) GB de RAM: cierra el navegador y otros programas antes de jugar\.$/, 'Your PC has $1 GB of RAM: close the browser and other programs before playing.'],
    [/^Versión (.+)\. Esta página solo se ve en esta PC\. Ábrela cuando quieras desde el menú Inicio:$/, 'Version $1. This page is only visible on this PC. Open it anytime from the Start menu:'],
    [/^Leyendo la CPU a (\d+) °C\.$/, 'Reading the CPU at $1 °C.'],
    [/^(\d+) juegos de Steam, Xbox y Epic\.$/, '$1 Steam, Xbox and Epic games.'],
    [/^Tus botones, el PIN y las portadas están en (.+)\. Para cambiar el PIN usa Ajustes → Seguridad en el panel\.$/, 'Your buttons, PIN and covers are in $1. To change the PIN use Settings → Security in the panel.'],
    [/^Perfil: (.+)$/, 'Profile: $1'],
    [/^Jugando ahora · (.+)$/, 'Playing now · $1'],
    [/^Windows tiene como pública tu red «(.+)», así que GameDeck no responde ahí\. Si es la red de tu casa, márcala como privada: Configuración → Red e Internet → tu red → Perfil de red: Privada\. Si estás en una cafetería, escuela u hotel, déjala así\.$/, 'Windows has your network “$1” set as public, so GameDeck does not answer there. If it is your home network, make it private: Settings → Network & Internet → your network → Network profile type: Private. If you are at a café, school or hotel, leave it as is.'],
    [/^Actualización fallida: (.+)$/, function (m, x) { return 'Update failed: ' + tr(x); }],
    [/^Dispositivo nuevo entró con el PIN: (.+)\. Si no fuiste tú, cambia el PIN\.$/, 'New device signed in with the PIN: $1. If it was not you, change the PIN.'],
    [/^línea (\d+): (.+)$/, function (m, n, x) { return 'line ' + n + ': ' + tr(x); }],
    [/^«(.+)» no se reconoce$/, '“$1” is not recognized'],
    [/^máximo (\d+) pasos$/, 'at most $1 steps'], [/^tecla desconocida: (.+)$/, 'unknown key: $1'],
    [/^el archivo (.+) llegó dañado; no se cambió nada$/, 'the file $1 arrived damaged; nothing was changed'],
    [/^⚠ (.+)$/, function (m, x) { return '⚠ ' + tr(x); }],
    [/^• (.+)$/, function (m, x) { return '• ' + tr(x); }],
    [/^· (\d+ h \d+ min|\d+ min|\d+ h) · (.+)$/, function (m, d, x) { return '· ' + d + ' · ' + tr(x); }],
    [/^(ventiladores|Ventiladores) (automáticos|silenciosos|al máximo)(.*)$/, function (m, a, b, rest) { return tr('Ventiladores ' + b) + rest.replace(/Alto rendimiento|Equilibrado|Economizador|plan de energía|salida de audio/g, function (z) { return {'Alto rendimiento': 'High performance', 'Equilibrado': 'Balanced', 'Economizador': 'Power saver', 'plan de energía': 'power plan', 'salida de audio': 'audio output'}[z]; }); }]
  ];

  function tr(s) {
    if (!s) return s;
    var t = s.trim();
    if (!t) return s;
    if (Object.prototype.hasOwnProperty.call(D, t)) return s.replace(t, D[t]);
    for (var i = 0; i < P.length; i++) {
      if (P[i][0].test(t)) return s.replace(t, t.replace(P[i][0], P[i][1]));
    }
    if (t.indexOf('\n') >= 0) {             // listas de varias líneas (razones, notas)
      var lines = t.split('\n'), changed = false;
      for (var k = 0; k < lines.length; k++) { var x = tr(lines[k]); if (x !== lines[k]) { lines[k] = x; changed = true; } }
      if (changed) return s.replace(t, lines.join('\n'));
    }
    return s;
  }
  window.gdT = tr;

  var ATTRS = ['placeholder', 'aria-label', 'title', 'data-label'];
  function walk(root) {
    if (root.nodeType === 3) { var v = tr(root.nodeValue); if (v !== root.nodeValue) root.nodeValue = v; return; }
    if (root.nodeType !== 1 || root.tagName === 'SCRIPT' || root.tagName === 'STYLE' || root.isContentEditable) return;
    if (root.tagName === 'INPUT' || root.tagName === 'TEXTAREA' || root.tagName === 'SELECT') { /* valores del usuario: no */ }
    for (var a = 0; a < ATTRS.length; a++) {
      var val = root.getAttribute && root.getAttribute(ATTRS[a]);
      if (val) { var nv = tr(val); if (nv !== val) root.setAttribute(ATTRS[a], nv); }
    }
    if (root.tagName === 'TEXTAREA') return;
    for (var c = root.firstChild; c; c = c.nextSibling) walk(c);
  }
  function start() {
    walk(document.body);
    new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var m = muts[i];
        if (m.type === 'characterData') walk(m.target);
        else if (m.type === 'attributes') walk(m.target);
        else for (var j = 0; j < m.addedNodes.length; j++) walk(m.addedNodes[j]);
      }
    }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS});
    document.title = document.title.replace('Demo', 'Demo');
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
