// Página web de GameDeck en inglés: está escrita en español y este archivo traduce lo que se ve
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
    'Funciones': 'Features', 'Cómo funciona': 'How it works', 'Requisitos': 'Requirements', 'Preguntas': 'FAQ', 'Demo': 'Demo', 'Conectar': 'Connect', 'Descargar': 'Download',
    'Tu PC tiene un segundo monitor. Está en tu mochila.': 'Your PC has a second monitor. It is in your backpack.',
    'GameDeck convierte tu iPad, tablet o celular en el panel de tu computadora: FPS y temperaturas a la vista, tus juegos con portada y los controles que usas mientras juegas.': 'GameDeck turns your iPad, tablet or phone into your computer\'s dashboard: FPS and temperatures at a glance, your games with their covers, and the controls you use while playing.',
    'Descargar gratis para Windows': 'Download free for Windows', 'Probar la demo': 'Try the demo',
    'Windows 10 y 11 · Funciona en cualquier navegador · Sin cuentas ni suscripciones': 'Windows 10 and 11 · Works in any browser · No accounts or subscriptions',
    'de actualización en vivo': 'live refresh', 'tus juegos aparecen solos': 'your games appear automatically', '0 apps': '0 apps',
    'que instalar en el iPad': 'to install on the iPad', '100% local': '100% local', 'nada sale de tu casa': 'nothing leaves your home',
    'Todo lo que buscabas en Afterburner, fuera de la pantalla del juego': 'Everything you used Afterburner for, off the game screen',
    'Sin superposiciones encima del juego ni tener que salirte para cambiar algo.': 'No overlays on top of the game and no alt-tabbing to change something.',
    'FPS, 1% bajo y frametime': 'FPS, 1% low and frametime', 'Medidos con PresentMon de Intel, el mismo método que usan los análisis de rendimiento.': 'Measured with Intel\'s PresentMon, the same method performance reviews use.',
    'Temperaturas y uso': 'Temperatures and usage', 'CPU, GPU, RAM y VRAM con gráficas del último minuto. Avisa en amarillo y rojo cuando algo se calienta.': 'CPU, GPU, RAM and VRAM with charts of the last minute. Yellow and red warnings when something heats up.',
    'Tus juegos con portada': 'Your games with covers', 'Detecta Steam, Xbox/Game Pass y Epic. Con un toque se abren; al jugar, aparece un menú solo para ese juego.': 'Detects Steam, Xbox/Game Pass and Epic. One tap opens them; while playing, a menu just for that game appears.',
    'Control del juego abierto': 'Control the running game', 'Minimizar, traer al frente, pantalla completa, silenciar solo el juego, captura, grabar y cerrar si se congela.': 'Minimize, bring to front, fullscreen, mute just the game, screenshot, record and close it if it freezes.',
    'Audio y conexiones': 'Audio and connections', 'Cambia de audífonos a bocinas, ajusta el micrófono, silencia Discord y revisa la batería de tus mandos.': 'Switch between headphones and speakers, adjust the mic, mute Discord and check your controllers\' battery.',
    'Ventiladores y energía': 'Fans and power', 'Modo silencioso o máximo, velocidad por ventilador y plan de energía, con protecciones de temperatura.': 'Quiet or max mode, per-fan speed and power plan, with temperature safeguards.',
    'Supervisión y tirones': 'Monitoring and stutters', 'Frametime en vivo y los últimos 15 minutos para revisar después: tirones marcados, temperaturas y alertas de calor, VRAM llena o baja de velocidad.': 'Live frametime and the last 15 minutes to review later: marked stutters, temperatures, and alerts for heat, full VRAM or throttling.',
    'Perfiles por juego': 'Per-game profiles', 'Ventiladores, plan de energía, salida de audio y límite de la GPU que se aplican solos al abrir cada juego y se revierten al cerrarlo.': 'Fans, power plan, audio output and GPU limit applied automatically when each game opens, and reverted when it closes.',
    'Resumen de cada partida': 'Summary of every match', 'Al cerrar un juego: FPS promedio, 1 % y 0.1 % bajo, tirones y temperaturas máximas, con su gráfica.': 'When a game closes: average FPS, 1% and 0.1% lows, stutters and peak temperatures, with a chart.',
    'Tus propios botones': 'Your own buttons', 'Crea atajos de teclado, abre programas o enlaces y arma tus grupos desde el iPad. Además: horas jugadas, recientes y aviso de actualizaciones de Steam.': 'Create keyboard shortcuts, open programs or links and build your groups from the iPad. Plus: hours played, recent games and Steam update notices.',
    'Al abrir un juego, el panel cambia a sus controles.': 'When a game opens, the panel switches to its controls.', 'También en el celular.': 'On your phone too.',
    'Ventiladores con mínimo de seguridad y regreso automático si sube la temperatura.': 'Fans with a safety minimum and automatic fallback if temperature rises.',
    'Listo en dos minutos': 'Ready in two minutes', 'Un instalador hace todo y te explica cada paso. No necesitas instalar nada en el iPad ni crear cuentas.': 'One installer does everything and explains each step. Nothing to install on the iPad and no accounts.',
    '1. Instala GameDeck en tu PC': '1. Install GameDeck on your PC', 'Abre GameDeckSetup.exe y sigue los pasos. Antes de instalar te explica por qué pide permisos de Windows y qué configura.': 'Open GameDeckSetup.exe and follow the steps. Before installing it explains why it asks for Windows permissions and what it sets up.',
    '2. Conecta tu iPad': '2. Connect your iPad', 'Al terminar se abre en la PC una página con un código QR: apúntale con la cámara del iPad o celular. O escribe el código de conexión en': 'When it finishes, a page with a QR code opens on the PC: point your iPad or phone camera at it. Or enter the connection code at',
    '. Tienen que estar en el mismo Wi-Fi.': '. They must be on the same Wi-Fi.', '3. Agrégalo a tu pantalla de inicio': '3. Add it to your home screen',
    'Se abre en pantalla completa como una app. A partir de ahí GameDeck arranca solo con Windows.': 'It opens full screen like an app. From then on GameDeck starts with Windows by itself.',
    'En la PC': 'On the PC', 'Windows 10 u 11 de 64 bits': 'Windows 10 or 11, 64-bit', 'Tarjeta NVIDIA, AMD o Intel': 'NVIDIA, AMD or Intel graphics',
    'La PC y el iPad en la misma red (Wi-Fi o cable, mismo router)': 'PC and iPad on the same network (Wi-Fi or cable, same router)', 'Para ver el panel': 'To view the panel',
    'iPad con iOS 12 o posterior, incluso modelos viejos': 'iPad with iOS 12 or later, even old models', 'Celulares y tablets Android': 'Android phones and tablets',
    'Cualquier navegador: otra laptop, una tele con navegador': 'Any browser: another laptop, a TV with a browser', 'Preguntas frecuentes': 'Frequently asked questions',
    '¿Es gratis?': 'Is it free?', 'Sí. GameDeck es gratuito, de código abierto (licencia GPLv3) y no tiene suscripciones ni funciones de pago.': 'Yes. GameDeck is free, open source (GPLv3 license) and has no subscriptions or paid features.',
    '¿Afecta el rendimiento de mis juegos?': 'Does it affect my games\' performance?', 'Muy poco: lee los sensores una vez por segundo y no dibuja nada encima del juego.': 'Very little: it reads the sensors once per second and draws nothing on top of the game.',
    '¿Es seguro? ¿Alguien puede controlar mi PC?': 'Is it safe? Can someone control my PC?',
    'Solo responde a dispositivos de tu red local, nunca a internet, y los botones piden un PIN de 6 dígitos. Tras 5 intentos fallidos se bloquea un rato. Ningún dato sale de tu casa.': 'It only answers devices on your local network, never the internet, and buttons require a 6-digit PIN. After 5 failed attempts it locks for a while. No data leaves your home.',
    'Windows dice "Windows protegió tu PC"': 'Windows says "Windows protected your PC"', 'Aparece con programas nuevos que todavía no tienen firma digital. Toca "Más información" y luego "Ejecutar de todas formas".': 'It shows up for new programs that do not have a digital signature yet. Tap "More info" and then "Run anyway".',
    '¿Por qué pide permisos de administrador?': 'Why does it ask for administrator rights?',
    'Windows solo deja medir FPS (con PresentMon, de Intel) y leer temperaturas y ventiladores (con LibreHardwareMonitor) a programas con esos permisos. Se aceptan una vez al instalar: después arranca solo con Windows mediante una tarea llamada "GameDeck", sin volver a preguntar.': 'Windows only lets programs with those rights measure FPS (with Intel\'s PresentMon) and read temperatures and fans (with LibreHardwareMonitor). You accept them once when installing: after that it starts with Windows through a task called "GameDeck", without asking again.',
    '¿Qué cambia en mi PC al instalar?': 'What changes on my PC when installing?',
    'Copia GameDeck en Archivos de programa, agrega una regla "GameDeck" al firewall (puerto 8080, solo para tu red) y, si lo eliges, la tarea de inicio automático. Al desinstalar se quita todo y los ventiladores regresan a automático.': 'It copies GameDeck to Program Files, adds a "GameDeck" firewall rule (port 8080, your network only) and, if you choose, the startup task. Uninstalling removes everything and fans go back to automatic.',
    '¿Para qué necesito Xbox Game Bar?': 'Why do I need Xbox Game Bar?',
    'Los botones de grabar usan Xbox Game Bar, la grabación que viene con Windows. Si tu PC no la tiene, el instalador te ofrece instalarla gratis desde Microsoft Store. Para "Guardar últimos 30 s" además activa en Windows: Configuración → Juegos → Capturas → Grabar lo que ha sucedido.': 'The record buttons use Xbox Game Bar, the recording built into Windows. If your PC does not have it, the installer offers to install it free from the Microsoft Store. For "Save last 30 s" also turn on in Windows: Settings → Gaming → Captures → Record what happened.',
    '¿Qué es PawnIO y por qué lo instala?': 'What is PawnIO and why does it install it?',
    'Es el controlador gratuito y de código abierto (pawnio.eu) que LibreHardwareMonitor usa para leer la temperatura del CPU y mover los ventiladores de la tarjeta madre. Reemplazó al antiguo WinRing0, que Windows Defender bloquea. El instalador te lo ofrece si falta; sin él GameDeck funciona, pero sin temperatura del CPU ni control de esos ventiladores.': 'It is the free, open-source driver (pawnio.eu) LibreHardwareMonitor uses to read CPU temperature and control motherboard fans. It replaced the old WinRing0, which Windows Defender blocks. The installer offers it if missing; without it GameDeck works, but without CPU temperature or control of those fans.',
    '¿Funciona con AMD, Intel y en laptops?': 'Does it work with AMD, Intel and on laptops?',
    'Sí. FPS, botones, grabación y biblioteca funcionan con cualquier marca. Temperaturas y uso se leen en NVIDIA, AMD (Ryzen y Radeon) e Intel. El límite de energía de la GPU solo existe en NVIDIA. En laptops y gráficas integradas normalmente no se pueden mover los ventiladores: el panel te lo indica y se manejan solos.': 'Yes. FPS, buttons, recording and the library work with any brand. Temperatures and usage are read on NVIDIA, AMD (Ryzen and Radeon) and Intel. The GPU power limit only exists on NVIDIA. On laptops and integrated graphics fans usually cannot be controlled: the panel tells you and they run on their own.',
    '¿Cómo se actualiza?': 'How does it update?',
    'Solo. GameDeck revisa cada 6 horas si hay una versión nueva y te avisa en el panel con sus novedades. Al tocar "Actualizar" descarga únicamente los archivos que cambiaron (normalmente unos pocos MB), revisa que lleguen completos y se reinicia en segundos. Tus botones, PIN y perfiles se conservan. Puedes apagar la búsqueda automática en Ajustes.': 'By itself. GameDeck checks every 6 hours for a new version and tells you in the panel what is new. Tapping "Update" downloads only the files that changed (usually a few MB), checks they arrived intact and restarts in seconds. Your buttons, PIN and profiles are kept. You can turn off automatic checks in Settings.',
    'Un juego no se cierra con el botón Cerrar': 'A game does not close with the Close button', 'Algunos juegos ignoran la orden normal de cierre; el panel te avisa. Usa "Forzar cierre" en el menú del juego.': 'Some games ignore the normal close command; the panel tells you. Use "Force close" in the game menu.',
    '¿Funciona fuera de casa?': 'Does it work away from home?',
    'Sí, sin abrir puertos de tu router: instala Tailscale (gratis) en tu PC y en tu iPad o celular con la misma cuenta. Crea una red privada cifrada solo entre tus dispositivos. GameDeck lo detecta y te muestra en Ajustes → Fuera de casa la dirección y el código para conectarte desde cualquier lugar.': 'Yes, without opening router ports: install Tailscale (free) on your PC and on your iPad or phone with the same account. It creates an encrypted private network only between your devices. GameDeck detects it and shows in Settings → Away from home the address and code to connect from anywhere.',
    'No me deja controlar el ventilador de mi tarjeta': 'I can\'t control my graphics card fan', 'Algunos modelos no permiten controlarlo por software. GameDeck lo detecta solo y lo deja en modo de solo lectura.': 'Some models do not allow software control. GameDeck detects it and leaves it read-only.',
    'Descarga GameDeck': 'Download GameDeck', 'Para Windows 10 y 11 (64 bits). Incluye PresentMon y LibreHardwareMonitor con sus licencias.': 'For Windows 10 and 11 (64-bit). Includes PresentMon and LibreHardwareMonitor with their licenses.',
    'Descargar el instalador': 'Download the installer', 'Ver el código': 'View the code', 'GameDeckSetup.exe, desde GitHub. ¿Prefieres sin instalar? Hay una': 'GameDeckSetup.exe, from GitHub. Prefer not to install? There is a',
    'versión portátil (.zip)': 'portable version (.zip)', 'GameDeck · Hecho para jugadores con un solo monitor': 'GameDeck · Made for gamers with a single monitor',
    'Privacidad': 'Privacy', 'Licencia GPLv3': 'GPLv3 license', 'Licencias de terceros': 'Third-party licenses',
    'Convierte tu iPad, tablet o celular en el panel de tu PC: FPS, temperaturas, tus juegos con portada, audio, ventiladores y más. Gratis para Windows.': 'Turn your iPad, tablet or phone into your PC\'s dashboard: FPS, temperatures, your games with covers, audio, fans and more. Free for Windows.',
    'GameDeck: el segundo monitor que ya tienes': 'GameDeck: the second monitor you already have', 'FPS, temperaturas y controles de tu PC en tu iPad o celular. Gratis para Windows.': 'Your PC\'s FPS, temperatures and controls on your iPad or phone. Free for Windows.',
    'Historial de partidas': 'Match history', 'Cada partida guarda su resumen: FPS promedio, 1 % y 0.1 % bajo, tirones y temperaturas máximas. Las flechas te dicen si mejoró o empeoró contra la anterior.': 'Every match keeps its summary: average FPS, 1% and 0.1% lows, stutters and peak temperatures. Arrows tell you if it got better or worse than the previous one.',
    'Perfil recomendado': 'Recommended profile', 'GameDeck revisa tu hardware y tus partidas y te sugiere ventiladores, plan de energía y límite de la GPU para cada juego, explicando por qué.': 'GameDeck looks at your hardware and your matches and suggests fans, power plan and GPU limit for each game, explaining why.',
    'Atajos de teclado, programas, enlaces o varios pasos seguidos (abrir Discord, esperar, silenciar el micrófono). Además: horas jugadas y aviso de actualizaciones de Steam.': 'Keyboard shortcuts, programs, links or several steps in a row (open Discord, wait, mute the mic). Plus: hours played and Steam update notices.',
    'Lo que suena': 'Now playing', 'La canción de Spotify, el navegador o el reproductor de Windows con sus controles, sin cuentas ni claves.': 'The song in Spotify, the browser or the Windows media player with its controls, no accounts or keys.',
    'Fuera de casa y varias PCs': 'Away from home and several PCs', 'Con Tailscale (gratis) lo usas desde cualquier lugar sin abrir puertos. Guarda varias PCs y cambia entre ellas desde el iPad.': 'With Tailscale (free) you use it from anywhere without opening ports. Save several PCs and switch between them from the iPad.',
    'A tu gusto': 'Your way', 'Tema claro u oscuro, eliges qué tarjetas ver, en español o inglés, y se actualiza solo descargando únicamente lo que cambió.': 'Light or dark theme, choose which cards to show, in English or Spanish, and it updates itself downloading only what changed.',
    'Compara cada partida con la anterior.': 'Compare every match with the previous one.',
    // Conectar
    'Conecta con tu PC': 'Connect to your PC', 'Escribe el código que muestra GameDeck en tu PC (en la página de bienvenida). Puedes guardar varias PCs y cambiar entre ellas desde aquí.': 'Enter the code GameDeck shows on your PC (on the welcome page). You can save several PCs and switch between them here.',
    'Mis PCs': 'My PCs', 'Agregar otra PC': 'Add another PC', 'Código de conexión': 'Connection code', 'Nombre de esta PC (opcional)': 'Name of this PC (optional)',
    'El iPad o celular tiene que estar en el mismo Wi-Fi que tu PC': 'The iPad or phone must be on the same Wi-Fi as your PC',
    ', o tener Tailscale encendido si usas el código de "Fuera de casa". La conexión va directo de este dispositivo a tu PC; GameDeck no la guarda ni la ve.': ', or have Tailscale on if you use the "Away from home" code. The connection goes straight from this device to your PC; GameDeck neither stores nor sees it.',
    'Si dejó de funcionar, puede que tu router le haya dado otra dirección a la PC. Revisa el código nuevo en GameDeck.': 'If it stopped working, your router may have given the PC another address. Check the new code in GameDeck.',
    '¿Aún no tienes GameDeck?': 'Don\'t have GameDeck yet?', 'Descárgalo aquí': 'Download it here', 'Conectar · GameDeck': 'Connect · GameDeck',
    'Escribe el código que muestra GameDeck en tu PC para abrir tu panel.': 'Enter the code GameDeck shows on your PC to open your panel.',
    'Tu código, p. ej. ABC-123-XYZ': 'Your code, e.g. ABC-123-XYZ', 'Por ejemplo: PC del cuarto': 'For example: Bedroom PC', 'Mi PC': 'My PC',
    'El código está incompleto.': 'The code is incomplete.', 'El código está incompleto o le sobran letras.': 'The code is incomplete or has extra letters.',
    'El código no es válido. Revisa que esté bien escrito.': 'The code is not valid. Check that it is typed correctly.',
    // Privacidad
    '← Volver a GameDeck': '← Back to GameDeck', 'Aviso de privacidad': 'Privacy notice', 'Última actualización: diciembre de 2026': 'Last updated: December 2026',
    'El programa': 'The program', 'GameDeck funciona completamente dentro de tu red local. No crea cuentas, no envía tus datos a ningún servidor y no usa analíticas. Las temperaturas, juegos, dispositivos y configuraciones se quedan en tu computadora.': 'GameDeck works entirely within your local network. It creates no accounts, sends your data to no server and uses no analytics. Temperatures, games, devices and settings stay on your computer.',
    'El programa solo se conecta a internet para tres cosas, sin mandar ningún dato tuyo:': 'The program only connects to the internet for three things, without sending any of your data:',
    'Descargar las portadas de tus juegos de Steam desde los servidores de Steam, una sola vez por juego.': 'Downloading your Steam game covers from Steam\'s servers, once per game.',
    'Revisar en GitHub si hay una versión nueva de GameDeck (cada 6 horas; se puede apagar en Ajustes) y, si tú lo pides, descargarla.': 'Checking GitHub for a new GameDeck version (every 6 hours; can be turned off in Settings) and, if you ask, downloading it.',
    'Medir el ping: cada 5 segundos abre y cierra una conexión con Cloudflare (1.1.1.1) o Google (8.8.8.8) para saber cuánto tarda. No se envía ningún dato.': 'Measuring ping: every 5 seconds it opens and closes a connection to Cloudflare (1.1.1.1) or Google (8.8.8.8) to time it. No data is sent.',
    'Este sitio web': 'This website', 'Este sitio se aloja en GitHub Pages. GitHub puede registrar datos técnicos de las visitas (como la dirección IP) para operar y proteger su servicio, según su propia política de privacidad.': 'This site is hosted on GitHub Pages. GitHub may log technical visit data (such as IP address) to operate and protect its service, under its own privacy policy.',
    'Si en el futuro se muestran anuncios de Google AdSense, Google y sus socios podrán usar cookies para mostrar anuncios según tus visitas a este y otros sitios. Puedes desactivar los anuncios personalizados en': 'If Google AdSense ads are shown in the future, Google and its partners may use cookies to show ads based on your visits to this and other sites. You can turn off personalized ads in',
    'la configuración de anuncios de Google': 'Google\'s ad settings', '. Este aviso se actualizará antes de activarlos.': '. This notice will be updated before enabling them.',
    'Contacto': 'Contact', 'Para dudas sobre privacidad, abre un reporte en el repositorio del proyecto en GitHub.': 'For privacy questions, open an issue in the project\'s GitHub repository.',
    'Privacidad · GameDeck': 'Privacy · GameDeck',
    'Panel de GameDeck en un iPad: FPS, temperaturas de CPU y GPU y portadas de juegos': 'GameDeck panel on an iPad: FPS, CPU and GPU temperatures and game covers',
    'Menú del juego abierto con botones para minimizar, silenciar y cerrar': 'Open game menu with buttons to minimize, mute and close', 'GameDeck en un celular': 'GameDeck on a phone',
    'Supervisión con el historial de partidas': 'Monitoring with match history', 'Pestaña Componentes con ventiladores, discos y plan de energía': 'Components tab with fans, disks and power plan'
  };
  var P = [
    [/^Conectando con (.+)…$/, function (m, x) { return 'Connecting to ' + (x === 'tu PC' ? 'your PC' : x) + '…'; }],
    [/^Abrir (.+)$/, 'Open $1'], [/^Quitar (.+)$/, 'Remove $1'],
    [/^El código tiene un carácter que no existe: (.+)$/, 'The code has a character that does not exist: $1']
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
    document.title = tr(document.title);
    var imgs = document.querySelectorAll('img[data-en]');
    for (var q2 = 0; q2 < imgs.length; q2++) imgs[q2].setAttribute('src', imgs[q2].getAttribute('data-en'));
    var alts = document.querySelectorAll('img[alt]');
    for (var q3 = 0; q3 < alts.length; q3++) alts[q3].setAttribute('alt', tr(alts[q3].getAttribute('alt')));
    var md = document.querySelectorAll('meta[name=description],meta[property="og:title"],meta[property="og:description"]');
    for (var q = 0; q < md.length; q++) md[q].setAttribute('content', tr(md[q].getAttribute('content')));
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
