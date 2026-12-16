# GameDeck - Cambios a considerar para equipararnos con la competencia
Fecha: 7 de diciembre de 2026  
Marca cada punto cambiando `[ ]` por `[x]` cuando quede listo.

Competencia directa revisada:
- Monitoreo: PC HW Monitor (Android, código abierto), Pitikapp Remote Dashboard,
  Zal, MetricViewer, Pulse Monitor, Cores, AIDA64 RemoteSensor, HWiNFO.
- Botonera: Touch Portal, Macro Deck, Deckboard, Unified Remote.

## 1. ACCESO FUERA DE CASA  (prioridad alta)
Quién lo tiene: PC HW Monitor (Cloudflare Tunnel), AIDA64, Cores.
Qué hacer:
- [x] Opción sencilla: guía e integración con Tailscale (ya era el pendiente 6).
- [ ] Opción automática: túnel tipo Cloudflare activable desde Ajustes.
- [ ] Conexión cifrada (HTTPS) cuando se use fuera de la red local.
- [ ] El PIN y el código de conexión deben seguir protegiendo el acceso.

## 2. COMPATIBILIDAD CON MÁS HARDWARE  (prioridad alta)
- [x] Revisión de código para AMD, Intel y laptops (7 dic 2026): nombres de sensores Ryzen, protección de
      ventiladores en Ryzen, ventilador de Radeon, gráficas integradas, elegir la dedicada, aviso sin ventiladores.
- [x] El instalador ofrece PawnIO (sin él no hay temperatura del CPU ni ventiladores en PCs nuevas).
Quién lo tiene: AIDA64 y HWiNFO leen muchísimos más sensores.
Qué hacer:
- [ ] Probar en PCs con gráfica AMD y con gráfica integrada Intel.
      (Hoy el límite de energía y el estrangulamiento usan NVML, solo NVIDIA.)
- [ ] Probar con procesadores AMD Ryzen (temperaturas y relojes vía LHM).
- [ ] Probar en laptops (batería, gráfica doble, ventiladores sin control).
- [ ] Que las tarjetas sin datos se oculten solas en lugar de mostrar vacíos.
- [ ] Opción de leer sensores de HWiNFO si el usuario ya lo usa.

## 3. VARIAS PCs DESDE UN MISMO DISPLAY  (prioridad media)
Quién lo tiene: PC HW Monitor (pestañas por PC).
Qué hacer:
- [x] Guardar varias PCs en el iPad/celular y cambiar entre ellas.
- [ ] Nombre y color por PC.

## 4. PRESENCIA Y CONFIANZA  (prioridad media)
Quién lo tiene: todos están en App Store / Google Play o tienen años de comunidad.
Qué hacer:
- [ ] Terminar la página pública (GitHub Pages) y "Conectar" con código.
- [x] Hacer que la web se pueda "instalar" en la pantalla de inicio (PWA) con
  ícono y pantalla completa, para que se sienta como app.
- [ ] Capturas y un video corto en la página y en el README.
- [ ] Publicar en Reddit (r/pcmasterrace, r/Steam, r/buildapc) y foros en español.
- [ ] Canal de reportes de fallas (GitHub Issues) y plantilla para reportarlas.
- [ ] Firmar el instalador para evitar el aviso de SmartScreen de Windows.

## 5. INTEGRACIONES Y PLUGINS  (prioridad media)
Quién lo tiene: Touch Portal (OBS, Philips Hue, domótica, plugins), Macro Deck.
Qué hacer:
- [ ] OBS: descartado por ahora (7 dic 2026); el código quedó en el historial de GitHub.
- [x] Spotify / reproductor con portada y control.
- [x] Más tipos de botón: multiacción (varios pasos), texto, abrir web, carpeta.
- [ ] A futuro: sistema sencillo de plugins para que otros agreguen funciones.

## 6. FUNCIONES DE MONITOREO QUE OTROS TIENEN  (prioridad baja)
- [x] Red: velocidad de subida/bajada y ping (PC HW Monitor, Pulse, MetricViewer).
- [x] Discos: lectura/escritura, temperatura y salud SSD (Cores, Pulse).
- [x] Consumo en watts de CPU y GPU con gráfica (MetricViewer).
- [ ] Historial más largo opcional (hoy 15 min; PC HW Monitor guarda 1 hora).
- [x] Tablero personalizable: mover y elegir tarjetas (MetricViewer, Pitikapp).
- [x] Temas de color claro/oscuro (PC HW Monitor tiene 9 paletas).
- [x] Inglés listo (9 dic 2026). Más idiomas después.

## 7. EXTRAS QUE NOS DIFERENCIARÍAN MÁS  (ideas)
- [ ] "¿Puedo correr este juego?" con el hardware detectado (Zal lo tiene).
- [x] Comparar sesiones del mismo juego (antes/después de un cambio de ajustes).
- [ ] Notificaciones en el celular cuando hay alerta, aunque el panel esté cerrado.
- [ ] Soporte para Linux o Mac (todos los de botonera son multiplataforma).

## SEGURIDAD (revisión del 7 dic 2026, para la v1.0.6)
- [x] Bloqueo general si muchos dispositivos fallan el PIN (antes solo por dispositivo; se podía rotar de IP)
- [x] Órdenes solo en JSON y con origen correcto (una página web ajena ya no puede mandar órdenes desde tu navegador)
- [x] Rutas de programas, dispositivos y perfiles ahora piden PIN para leerse (antes cualquiera en tu Wi-Fi las veía)
- [x] Ajustes → Seguridad: cambiar PIN desde el panel y ver avisos de intentos fallidos
- [ ] Probar todo lo anterior en la PC antes de publicar la v1.0.6

## PRUEBAS PENDIENTES EN LA PC ANTES DE PUBLICAR LA v1.0.6
Revisión del 16 dic 2026 desde la nube (Linux, módulos de Windows simulados, Chromium). La PC no estuvo
disponible para esta sesión, así que lo de Windows sigue pendiente. Resultado: 73/73 pruebas automáticas pasan.
- [ ] Seguridad: el panel funciona normal, cambiar el PIN desde Ajustes, aviso al poner un PIN equivocado
      Verificado en la nube: un PIN equivocado pide el PIN; con el correcto el panel carga; "Cambiar PIN" da uno nuevo,
      el dispositivo lo guarda y el viejo deja de servir (401); 5 intentos equivocados → bloqueo de 60 s (429) y aviso
      en Ajustes → Seguridad; Host ajeno → 403; Origin ajeno → 403; POST que no es JSON → 415.
      Nota: un solo PIN equivocado no aparece como aviso (solo en actividad.log); el aviso sale al 5.º intento.
      Falta en la PC: lo mismo desde el iPad.
- [ ] Historial: jugar una partida de más de 1 minuto, ver que quede guardada y pedir el perfil recomendado
      Verificado en la nube solo por pruebas automáticas (guardado, tope, comparación y recomendación). Falta jugar en la PC.
- [ ] Tablero: red, ping, disco y watts con datos reales; discos en Componentes; ocultar tarjetas; tema claro
      Verificado en la nube: tema claro y ocultar tarjetas funcionan y se recuerdan al recargar. Falta: datos reales.
- [ ] Multimedia: que muestre lo que suena (Spotify / navegador) y que los botones lo controlen (necesita Windows)
- [ ] Botón de varios pasos (por ejemplo: abrir Discord, esperar, silenciar micrófono)
      Verificado en la nube: se crea desde el editor, aparece en el panel, corre los pasos en orden y rechaza más de 10.
      Detalle menor: el editor muestra "esperar: 1.0" en lugar de "esperar: 1". Falta en la PC (Discord lo prueba Demian).
- [ ] Mis PCs: que guarde la PC en la página Conectar
      Verificado en la nube: el botón "Mis PCs" del panel abre Conectar con el código; Conectar guarda, lista, abre
      y quita PCs. Falta probarlo en el iPad.
- [ ] Actualización automática de 1.0.5 a 1.0.6 con parche
      Verificado en la nube con el parche publicado en v1.0.6-beta.2: los 66 archivos pasan el SHA-256 del
      manifest.json, se aplica sobre una 1.0.5 simulada y rechaza un parche de otra versión. Falta en la PC
      (reemplazo del .exe abierto y reinicio) y generar el parche de la 1.0.6 final.
- [ ] Con algo extra: Tailscale (fuera de casa), instalador con PawnIO en una PC sin él
- [ ] Del usuario: pruebas de Discord; ajustar tirones jugando una partida real

## HECHO PARA LA v1.0.6 (7 dic 2026, falta probar en la PC)
- [x] Historial de partidas (solo resúmenes) con comparación contra la partida anterior
- [x] Perfil recomendado según el hardware y las partidas anteriores
- [x] Tema claro / oscuro / automático y manifiesto para instalar el panel como app
- [x] Fuera de casa con Tailscale (dirección y código en bienvenida y Ajustes)
- [x] Varias PCs: lista en la página Conectar y botón "Mis PCs"
- [x] Red, ping, disco, consumo; discos en Componentes; tablero personalizable
- [x] Botones de varios pasos y lo que suena ahora (OBS se quitó a pedido)
- [ ] Probar todo en la PC antes de publicar la v1.0.6
- [x] Pruebas automáticas en GitHub (73 pruebas, corren en cada cambio y antes de compilar)
- [x] Versión en inglés: panel, bienvenida, sitio, Conectar e instalador
- [x] Página y README con capturas nuevas (ES/EN), formularios de fallas e ideas
- [x] Canal beta en Ajustes; parches desde la versión anterior y desde la última estable
- [ ] Firma digital: solicitar SignPath Foundation (gratis; política lista en CODE_SIGNING.md). Lo hace el dueño del repo.
- [ ] Activar "Private vulnerability reporting" en Settings → Security del repositorio (lo hace el dueño)
- [ ] Pendiente del usuario: video y publicación en Reddit

## LO QUE YA NOS DISTINGUE (no perder)
- Monitor + botonera + control del juego en un solo panel.
- Perfiles automáticos por juego que se aplican y se deshacen solos.
- Resumen de partida, tirones, alertas e historial de supervisión.
- Biblioteca con horas de Steam y actualizaciones pendientes.
- Instalador único, código de conexión, en español, gratis y de código abierto.
- Actualización automática que baja solo los archivos que cambiaron.

## Revisión de seguridad (9 dic 2026)
Lista revisada: IDs en la URL, registro como admin, /admin, API keys, .env en Git, fuerza bruta,
chatbot, scripts en el perfil, archivos subidos, inyección SQL, ransomware y falta de registros.
- [x] Sin cuentas, sin /admin, sin base de datos, sin subida de archivos: no aplican.
- [x] Sin claves ni .env en el código ni en el historial de Git (pin.txt y botones.json ignorados).
- [x] PIN con bloqueo por dispositivo y de toda la red; textos escapados en la página.
- [x] Registro de actividad persistente (actividad.log) y avisos que sobreviven al reinicio.
- [x] Aviso cuando un dispositivo nuevo entra con el PIN.
- [x] El bloqueo general ya no deja fuera a tus dispositivos conocidos.
- [x] Verificación en dos pasos en GitHub (protege las actualizaciones automáticas).
- [x] Firewall solo en redes privadas y de dominio (más Tailscale); aviso en la bienvenida si tu red es pública.
- [x] El PIN también protege las lecturas (juegos, componentes, botones, supervisión).
- [x] Servidor: tamaño máximo de petición, cierre de conexiones colgadas y tope de 64 conexiones.
- [x] El código de conexión ya no viaja al servidor de la página pública (va después de #); aviso de no publicar capturas.
- [x] Sección de Seguridad en el README.
- [ ] HTTPS dentro de la red local (hoy solo va cifrado por Tailscale).
- [ ] Firmar el .exe con un certificado (evita el aviso de SmartScreen y confirma que es tuyo).
