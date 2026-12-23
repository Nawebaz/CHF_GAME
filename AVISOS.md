# Avisos para quien trabaje en Faro

Léelo antes de tocar la oficina (`web/office.js`) o su documentación. Lo más reciente, arriba.

## 2026-12-23 · Auditoría (v5.4.0)
- **Claude Code se lee de su registro** (`claude_sesion` en faro.py): una ficha por sesión que trabaja, con su tarea real. No enseñes mensajes, órdenes ni rutas privadas; solo la descripción, el archivo y el título.
- **`cloud` es dónde corre, no de qué marca es.** Un agente del PC no lleva ☁. Marca desconocida = `agent`, nunca Hermes.
- **Móvil**: la figura tiene que caber entera entre su cartel y el de la fila de delante (`deskPlan`, `cartelAlto`). Compruébalo con `oficina.html?demo=N` (N = 4, 5, 6, 8, 9 y 12) a 390 px antes de tocar la formación.
- **Órdenes de la bandeja**: firma siempre con `from:`. Sin firma, el agente recibe «sin firmar»; si no firma Nawe, no hace nada irreversible.
- **Lo que Faro escribe solo en la bóveda no puede depender de la hora del archivo** (`reciente` en vault_links.py): se realimenta y no para de reescribir.
- **No hay «fallos conocidos» de tests.** Si uno falla en la nube porque depende del PC, se simula o se omite diciendo por qué.

## 2026-12-22 · La recepción (v5.2.4)
- Quien llega a la oficina se presenta y recibe nombre, apellido, emojis y frase. **Si lanzas un programa pesado o en segundo plano, preséntalo**:
  `python3 ~/faro/tools/faro-entra.py "qué hace" --project X -- programa …` (o `--pid N` si ya corre). Sale solo al terminar.
- Los personajes están en `OFICIOS` (faro.py). Para añadir uno: nombre y apellido que no se repitan y, si se le reconoce por el programa, su ejecutable (nunca por sus argumentos).
- Lo desconocido entra en ámbar como Perico Palotes, Fulano Detal… **No lo pases a azul**: el nombre no quita que no se sepa qué hace.
- Claude, Hermes, Codex, Gemini y ChatGPT conservan su nombre (`cred.propio: false`): solo se les apunta de qué hacen hoy.

## 2026-12-10 · Flujo en directo (v4.7.0)
- `GET /api/flujo?since=N` / `POST /api/flujo` (FLUJO en faro.py, 600 eventos en memoria). El panel es `web/flujo.js` y vive en
  `#flujo`, fuera de `#side` y `#proj`: no lo metas en renderSide/renderProjects, que repintan cada 2 s.
- Lo que informa ya sale como informe: `flujo_agentes` se salta los ids de REPORTS y los commits que solo tocan reports.json.
- Paleta: fondo `#0B1512`, código `#8FDCAE` (el verde «trabaja»), marcas con sus colores. Nada de verde neón.

## 2026-11-17 16:10 · Diagnóstico del termómetro del Mac (v2.90)
- `mac-vigia.py` manda `vigia` (su versión, `VIGIA_V`) y `temp_diag` (por qué no hay temperatura). `POST /api/machine` los guarda. Si tocas el vigía, sube `VIGIA_V`.

## 2026-11-17 15:55 · Proyecto «Faro» y adiós al octógono (v2.89)
- `oct()` dibuja ahora un rectángulo redondeado (decisión de Nawe, 17 nov). Conserva el nombre y la firma: **no lo devuelvas a octógono** ni añadas esquinas cortadas nuevas.
- Proyecto `faro` en `config.example.json` (se suma solo a la config del usuario). Informad con `--project Faro` cuando trabajéis en Faro o la oficina.
- `infer_project()` mira primero id y nombre de todos los proyectos y después las palabras clave.

## 2026-11-17 15:05 · Mesas, tele y voz ilustradas (v2.88)
- `drawDeskBase` dibuja `scr.deskscreen` (k .53, alineado por su `screen`) y vuelve; `drawGtaTV` estira `scr.tv` para que su `screen` coincida con la tele (sin peana); `drawVoz` lleva bisel marfil. Si falta el sprite, cae al dibujo antiguo.
- Queda de la fase 2: efectos (pocos, la luz comunica estado) y decoración de la sala. Las placas octogonales de zonas siguen con la forma antigua.

## 2026-11-17 14:35 · Termómetros y proyectos en vivo (v2.87)
- `/api/machines` lleva también `build` (la obra de cada proyecto) para que los proyectos se refresquen cada 2 s. `POST /api/machine` acepta `cpu_temp`.
- `mac-vigia.py` manda `cpu_temp` (sensores HID de Apple Silicon por `ctypes`, en un proceso aparte; **sin probar en un Mac real**: si falla tres veces deja de intentarlo y no pasa nada más).
- Proyectos: `drawProjects` dibuja bloques redondeados y, con `agHead()`, las cabezas de quien trabaja en cada proyecto (de `S.ag`, en vivo). No vuelvas a las agujas.

## 2026-11-17 13:55 · Paleta nueva en toda la oficina (v2.85)
- Los colores de `office.js` se han pasado en bloque del neón a la paleta del rediseño. **Si añades algo, usa estos**: turquesa `#66d9ce` (antes `#7cf5ff`), verde «trabaja» `#8fdcae` (antes `#39ff88`/`#3ee08f`), ámbar `#f2c078` (antes `#facc15`), rosa GTA `#f08aa6` (antes `#ff3ea5`), lavanda `#aa9de8`, coral `#f29b7d`, alerta `#f0736e`; fondos `#141a24`–`#252f3b`. No reintroduzcas los neones antiguos.
- `glow()` atenúa todo un 25 %. Termómetro por equipo en los medidores (usa `gpu_temp`/`cpu_temp` de `/api/machines`).

## 2026-11-17 13:35 · Personaje genérico y orbe palantír (v2.84)
- Marca desconocida → `agent` (ya no `hermes`). Sin sprite propio se dibuja `gen0|gen1|gen2.<pose>` teñido con `genTint()` (ropa gris → color de la marca). Para dar dibujo propio a un agente nuevo: añade su fila al atlas con el nombre de su marca.
- El bibliotecario usa `biblio.<pose>`. El orbe se dibuja en código (cristal, aro fino gris y garras): no lo conviertas en sprite ni lo hagas de cerámica clara; debe recordar a un palantír.

## 2026-11-17 13:15 · Rediseño de la oficina, fase 1 (v2.83): el pixel art desaparece
- Dirección de arte nueva (de GPT, decidida por Nawe): «diorama 2D ilustrado, cálido». Paleta: pizarra `#252F3B`, marfil `#E8DDC9`, madera `#B88A62`, grafito `#394653`; acentos turquesa `#66D9CE`, coral `#F29B7D`, lavanda `#AA9DE8`. Contorno azul petróleo, nunca negro. **No añadas nada en pixel art ni neón duro.**
- Atlas nuevo `office-sprites.webp`: `<marca>.<pose>` (idle, walkA, walkB, coffee, talk, type1, type2, lounge) para claude, codex, gpt, hermes, local y biblio; `orb.*` (con `g` = centro y radio del cristal); `scr.*` (con `screen` = hueco de la pantalla); `deco.*`. Se monta con `extras/arte-oficina/montar-atlas.py`.
- `office-room.webp`: fondo de la sala (se hornea en `buildBg`). Las piezas `scr.*` y `deco.*` aún no se dibujan: son para la fase 2.
- Efectos, según la dirección: la luz comunica estado y no decora; hologramas como cristal, lentos y sin rejillas; partículas escasas.

## 2026-11-17 12:40 · Historia de la bóveda (v2.81)
- `vgHistory()` anima la bóveda por fecha de nacimiento (`c` en cada nodo del grafo; `VG.hist` mientras dura). Reutiliza `s.born`: no lo pises durante la animación.
- Ojo: `vgBindUI()` (arrastrar, girar y zoom en la vista grande de la bóveda) está definida pero **nadie la llama**; esos gestos no funcionan. No lo he tocado.

## 2026-11-17 12:10 · Posiciones reales de Obsidian en la bóveda (v2.80)
- `POST /api/vault/layout` `{nodes: [[id, x, y], …]}` lo manda el plugin de Obsidian «Faro · grafo» (`extras/obsidian-faro-grafo/`, se instala en `.obsidian/plugins/faro-grafo/` de la bóveda). `vault_graph()` devuelve `src` (`obsidian` o `faro`), `rc` (radio del grupo enlazado) y `src_at`.
- Si tocas el dibujo de la bóveda: con `src == "obsidian"` las posiciones NO son de Faro; no las recalcules ni las «mejores».

## 2026-11-16 16:40 · El bibliotecario sintetizando (v2.79)
- Contrato nuevo: quien sintetice la biblioteca reescribe `~/Biblioteca/sintesis.json` = `{fase, hechas, total, actual, motor}` al menos cada 2 min. Con eso Faro sienta a «Bibliotecario · síntesis» en su mesa; `isBiblio` reconoce los dos nombres (descarga y síntesis). No informes de esa tarea con otro agente duplicado.

## 2026-11-16 14:50 · La bóveda, como el grafo de Obsidian en 3D (v2.78)
- `vault_graph()` devuelve también **etiquetas** (`k: 1`, id `#etiqueta`) y **adjuntos** (`k: 2`, id con extensión). Lo que no tiene enlaces (`d: 0`) va en un cinturón (radio 0,40–0,47); lo enlazado, dentro de 0,31. `o: 3` = adjunto sin enlazar (no es un fallo). La forma ya no depende del calor ni de la carpeta.
- Oficina: **color por conexiones** (`degCol`), no por tránsito; el tránsito es solo un aro que late. Los nodos `ring` no entran en la física. El radio de choque depende del número de notas (`RB`): no vuelvas a poner uno fijo.
- Cámara: `VG.cam.zm` (zoom) y vista completa al abrir. Ojo al editar líneas largas: un `//` a media línea se come el resto (me pasó con `C.until`).

## 2026-11-16 13:55 · Figura propia del bibliotecario (v2.77)
- `isBiblio(a)` reconoce a «Bibliotecario · descarga» **por el nombre**: en `buildAgents` el id es `"a:" + nombre`, no el `live:…` del servidor (ojo si enganchas algo a un agente concreto). `drawLibrarian()` lo dibuja en código y se salta `spAgent`; no le pongas el sprite del faro.
- Pedido por Nawe: le parecía feo el sprite antiguo. Sin créditos de imagen.

## 2026-11-16 13:45 · La descarga de la biblioteca sale como agente (v2.76)
- `biblio_agent()` añade la ficha `live:biblio` («Bibliotecario · descarga») solo mientras `biblio_probe()` dice `running`; su mesa pinta `drawBiblioScreen()`. No lo sustituyas por informes ni lo dejes fijo: si no hay descarga, no hay agente.
- Construido sobre v2.75. Sin validar en pantalla real.

## 2026-11-16 13:05 · Oficina fluida, proyectos fieles y paneles nuevos (v2.75)
- **Rendimiento**: la física de la bóveda (`vgStep`) tiene tope de 3 pasos por fotograma, 14 atractores como mucho y choques por barrido. **No vuelvas a escalar los pasos con el tiempo del fotograma** ni a recorrer «todas las calientes × todas las notas»: con la bóveda entera caliente la oficina cayó a 3 fotogramas/s.
- **Calor**: relativo a la mediana (`vgHeat`); las lecturas con `via: "sistema"` (git, indexadores) no calientan ni en el servidor ni en el cliente.
- **Proyectos**: `build` llega ya resumido (`build_view`: `w7`, `d1`, `total`, 12 últimas). La altura de la aguja es `w7` a escala común. No uses `floors` para dibujar.
- **Paneles**: zonas `voice` («Voz y audio») e `image` («Imagen») en lugar de `mail` y `skills`. Acciones nuevas para informar: `--action voice`, `--action image`. `mail` cae en Escritura y `skills` en Código.

## 2026-11-16 11:10 · Monitor de la biblioteca offline (v2.74)
- Franja al pie de la bóveda: `BBR()`, `bibLive()`, `drawBiblio()` en `office.js`. **Faro sondea él mismo** con `biblio_probe()` (`~/Biblioteca/progreso.json` y `manifest.json`, o `biblioteca.dir`); no lo sustituyas por informes.
- **Contrato para quien descargue** (encargo en la bóveda, `_agentes/inbox/faro`, 16 nov): `progreso.json` = `{nivel, hecho_bytes, total_bytes, actual}`, reescrito al menos cada 2 min mientras se descarga; `manifest.json` = lista de `{id, disciplina[], idioma, licencia, bytes, fecha, sha256, ruta, estado}` con `estado: "ok"` solo tras comprobar el sha256.
- Los archivos de la biblioteca van fuera de la bóveda; en la bóveda solo el catálogo (`30 Recursos/Biblioteca/`).
- Sin validar en pantalla real: si pisa algo del grafo, mueve `BBR()`.

## 2026-11-16 09:05 · Créditos de imagen RESERVADOS para los sprites de Faro (orden de Nawe)
- Hasta nuevo aviso, **ningún agente gasta créditos ni cupo de generación de imágenes** (Astra, Higgsfield, cupo de imágenes de ChatGPT) en nada que no sea el rediseño de Faro y la oficina. Quien los usará es GPT.
- Todo lo demás (CHF, GTA VI, manga, pruebas) se dibuja en código, se hace con el motor local o espera.
- Nadie compra créditos ni cambia de plan. Si una tarea no puede seguir sin gastar, se para y se avisa a Nawe.

## 2026-11-15 22:05 · Expertos en la oficina (v2.71)
- Si trabajas con un papel de experto (los de `20 Áreas/Expertos/` de la bóveda), informa con `--expert "<nombre del experto>"`: la oficina lo muestra con una insignia bajo tus pies mientras estés en `run`. Experto nuevo: «Investigación y fuentes» (dueño del banco de hechos y del radar de GTA VI).
- `gta_probe` rotula cada clip con el `id` de su `clip.json`.

## 2026-11-15 21:50 · Máquinas en directo, ficha de máquina y batería (v2.51–v2.70)
- **Faro sondea él mismo** (no depende de que nadie informe): `voz_probe()` (procesos y audios de `~/FaroTrabajo/voz`) y `gta_probe()` (lee `*/clip.json` bajo `~/Descargas/gta6` o `gta.dir`). Salen en `/api/machines` (`voz`, `gta`) y en el estado (`voz_probe`, `gta_probe`). No los quites ni los sustituyas por informes.
- **Contrato de la máquina de GTA VI**: un `clip.json` por clip, escrito por `gta.py` (kit en la bóveda, `_agentes/adjuntos/gta-maquina/`). Orden de tramos en `GTA_ST`: FUENTES, GUION, ITV GUION, VOZ, CAPTURA, RÓTULOS, MONTAJE, ITV VÍDEO, TALLER, EMPAQUE, PEAJE, PUBLICADO. El montaje va después de la voz. Los números `st` antiguos se conservan: no los renumeres.
- **Ficha de máquina**: clic en el monitor de GTA VI o en el de voz abre `machineSheetHTML(focus)` (hoja ancha `fo-wide`, se refresca sola conservando el scroll).
- **Batería en móvil**: `S.lite` (puntero grueso: 20 fps, 10 en reposo, dpr 1,5) y en `index.html` `LITE/QUIET` (sin lluvia, sondeos lentos, pausa con la pestaña oculta). Cualquier animación nueva debe respetarlos.
- **Orbe**: luz física (`spec()`), haz difuso del color de la tarea con entrada suave (`E.bk`), esquiva los bocadillos (`a.bub`), y deposita por las aristas hasta las notas realmente tocadas (`vgPath`, `VG.log`). Tope de 12 motas.
- **Bóveda**: las llamadas son lanzamientos desde la barandilla que caen bajo el cristal y no salen del octógono (máx. 8 a la vez); los pulsos de conexión son motas, no rayas.
- Agentes: entran y salen por teletransporte (`drawAgent` envuelve a `drawAgentBody`).

## 2026-11-15 09:58 · Monitor permanente de la voz narradora (v2.57)
- Bajo la tele de GTA VI. `vozLive()`/`drawVoz()` en `office.js`; el estado trae `voz_last`. **Quien genere voz debe informar con `--project voz`, `--state run` mientras genera y `ok` al parar**, y si puede el bloque `{"voz": {"paso": "…", "idioma": "es|en|pt", "cola": n, "revisar": n}}` por `--json`.
- Nota para la sesión de tokens: `office.js` de v2.55–v2.56 era el de v2.54 sin cambios; v2.57 lo sustituye. Los colores nuevos de la oficina siguen sin pasar a `tokens.js`.

## 2026-11-14 13:10 · Partículas gravitatorias con sprites de CHF y monitor de GTA VI persistente (v2.48–v2.49)
- Entre la bóveda y el orbe: partículas hechas con sprites del juego CHF (`web/office-chf.webp`: `fx_viento` remolino, `fx_iman` estela, `fx_chispa` llegada), teñidas del color de su nota y luego del orbe (`drawGravity`, `chfTinted`). Si se rehace el atlas, actualiza `CHF.v`.
- El estado trae `gta_last` (último informe con bloque `gta`, aunque sea viejo): la tele de GTA VI no se apaga.
- **Tokens comunes** («Plató nocturno», aviso de las 12:23): cuando lleguen `web/tokens.css`/`tokens.js`, los colores de la oficina (`TX`, `SEGC`, `PNEON`, zonas y canales) deben pasar a los tokens. Constrúyelo sobre la última versión de `release/` (v2.49 o posterior) para no perder lo de hoy.

## 2026-11-14 12:45 · «500 años después», monitor de GTA VI y ruta del orbe (v2.47)
- **Estilo**: cristal oscuro, filos de neón y hologramas, todo dibujado en código (sin créditos). Ayudantes en `office.js`: `txGlass`, `txText`, `txSeg`, `txBeam`, `txBubble`. **No reintroduzcas** el estilo «Bruto» (madera, pergamino, contorno negro): sus funciones ya no existen.
- **Mesas**: `DG(dk)` es geometría de código (tablero `st`, panel `sx/sy/sw/sh`, `top`, `seat`); ya no hay flexo (`lampGeo` eliminado) ni sprite de mesa. Zonas: `ZG()` devuelve `pad` y `scr` (puesto holográfico). Los sprites de mesa, flexo, zonas y buzón siguen en el atlas pero no se usan.
- **Proyectos**: agujas con un segmento por cosa hecha, color por tipo (`SEGC`: cian entregas, violeta artefactos, oro orgullo ×2, gris azulado obra guardada). Alto de segmento: `PFH()` (úsalo también en `buildingTop`).
- **Máquina GTA VI**: `gtaLive()` dice si trabaja (agente de GTA trabajando en la oficina, o informe con `gta` en `run` sin caducar), paso, última señal y recuento. La tele de Proyectos es su monitor, como el de Strata. **Si informas de la máquina, manda `--state run` mientras trabaje y `ok` al parar**, con el bloque `gta` (`--json`), para que la luz sea fiel.
- **Orbe**: mantiene su ruta (orden de mesa, sigue por donde iba si alguien entra o sale); sin trabajo se queda flotando y a los 25 s sobrevuela la bóveda.

## 2026-11-14 12:20 · Octógono, sin sala de descanso y orbe vivo (v2.46)
- El **octógono** es la clave de diseño de la oficina (bóveda central, zonas, entrada, proyectos, barra, suelo).
- **Ya no hay sala de descanso** (`L.rest` no existe): quien no trabaja se va y queda en el banquillo. El **buzón** está en la entrada (`BOX()`); la **tele de GTA VI** está dentro de Proyectos (`TVR()`, arriba a la derecha) — aviso para la sesión de GTA.
- El orbe se alimenta en tiempo real: sus últimos puntos de energía lo orbitan.
- Lavado de cara «500 años después»: hecho en v2.47.

## 2026-11-14 · El faro pasa a orbe flotante (decisión de Nawe)
- El faro deja de ser una torre física: es un **orbe flotante** (tipo palantír, diseño propio) que se activa como el ojo vigía, con las mismas directrices de siempre (el haz se estrecha y se fija más cuanto menos le queda a la tarea; si no hay nadie, parpadea y se atenúa).
- **Ciclo**: ilumina → enfoca → persigue → ilumina desde arriba (sobrevuela al trabajador) → siguiente.
- **Datos**: los puntos de datos e información vuelan hacia donde esté el orbe y lo alimentan con un golpe de energía del color que toque (su zona o canal).
- Sin torre: más espacio en la oficina y tono más futurista.
- Lo implementa «Claude · Orbe de la oficina». Si publicas una versión de Faro, constrúyela sobre la última de `release/` y no reintroduzcas la torre.
- **La bóveda pasa al centro de la oficina** (11:42): es el objeto central al que todos acuden (quien trabaja con ella va hasta ella); el orbe la sobrevuela y su gravedad afecta a lo de dentro como un ferrofluido magnético al pasar.
- Aviso también en la bóveda: `_agentes/inbox/{claude,codex,hermes}` y Diario de decisiones.
