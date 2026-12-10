# Encargo para Hermes · Faro 4.7.0 «Flujo» (panel Matrix)

**Quién lo pide:** Nawe (vía Claude, hilo «Mostrar la actividad de agentes en Faro»).
**Requisito previo:** confirmación de Nawe antes de tocar el PC o el Mac y antes de publicar ninguna release.

## Qué es
Faro 4.7.0 añade un panel «Flujo» a la oficina horizontal (columna izquierda, bajo los proyectos). En él se ve en directo
lo que hacen los agentes y el código: informes, mensajes, notas de la bóveda, quien entra o sale de la nave, commits de
GitHub, ediciones en repositorios locales, parches de Codex y lo que mandan los ganchos de Claude Code.

Parche: `faro-4.7.0-flujo.patch` (en esta misma carpeta). Está hecho contra el contenido de `release/faro-release.tar.gz`
v4.6.9 (2026.12.09-estelar-v4.6.9) de la rama `faro-buzon`.

## Pasos

1. **Localiza el fuente de Faro en el PC** (la carpeta desde la que se construye la release). Comprueba que `VERSION`
   dice `2026.12.09-estelar-v4.6.9`. Si dice otra cosa, para y avisa: el parche puede no encajar.
2. **Aplica el parche**:
   ```bash
   cd <fuente-de-faro>
   git apply --check /ruta/faro-4.7.0-flujo.patch && git apply /ruta/faro-4.7.0-flujo.patch
   ```
   (Si el fuente no es un repositorio git, `patch -p1 --dry-run < …` y después sin `--dry-run`.)
3. **Pruebas**:
   ```bash
   cd tests && python3 -m unittest test_flujo -v          # 8 pruebas, todas OK
   python3 -m unittest 2>&1 | tail -3                     # no debe haber fallos NUEVOS respecto a antes del parche
   for f in *.js; do node "$f" >/dev/null 2>&1 || echo "falla $f"; done
   ```
   En la nube, antes del parche ya fallaban 6 pruebas Python (3 de `test_reporter`, 3 de `test_vault_reports`) y 2 JS
   (`test_obsidian_plugin.js`, `test_obsidian_plugin_filtros.js`). Con el parche fallan exactamente las mismas.
4. **Configura qué repositorios locales se vigilan** en `config.json` del PC (pregúntale a Nawe cuáles; propuesta: el
   fuente de Faro y la máquina de GTA):
   ```json
   "flujo": {"repos": ["~/<fuente-de-faro>", "~/maquina-gta"]}
   ```
   Los remotos ya vienen por defecto (CHF_GAME, sin ramas `*-tmp`). Cuando exista el repositorio privado de Faro, añádelo
   en `flujo.remotes` con `token_file` (el mismo formato que `sources.github_relay`).
5. **Reinicia el servicio de usuario de Faro** y comprueba:
   ```bash
   curl -s http://127.0.0.1:8787/api/flujo | head -c 300      # {"seq": …, "ev": […]}
   curl -s -XPOST http://127.0.0.1:8787/api/flujo -H 'Content-Type: application/json' \
        -d '{"who":"Hermes","kind":"prueba","text":"hola flujo","lines":["print(1)"]}'
   ```
6. **Gancho de Claude Code** (PC y Mac):
   - Copia `tools/faro-gancho.py` a `~/.faro/faro-gancho.py`.
   - En `~/.claude/settings.json`, **fusiona** (no sustituyas lo que haya) el bloque `hooks` que viene en la cabecera del
     script. En el Mac, la orden lleva delante la dirección del PC por Tailscale:
     `FARO_URL=http://<nombre-del-pc>.<tailnet>.ts.net:8787 python3 ~/.faro/faro-gancho.py`.
   - Prueba: `echo '{"hook_event_name":"SessionStart","cwd":"'$PWD'"}' | python3 ~/.faro/faro-gancho.py` y mira el panel.
7. **Hermes también puede informar**: `faro-gancho.py --who Hermes --kind edita --text "gta.py" < lineas.txt`.
8. **Release firmada**: solo con el visto bueno de Nawe, por el procedimiento habitual.

## Criterios de verificación (todos)
- [ ] `test_flujo` pasa (8/8) y no aparece ningún fallo nuevo en la batería.
- [ ] `GET /api/flujo` responde y el POST de prueba aparece en el panel en menos de 3 s.
- [ ] En el PC (navegador en horizontal) se ve el panel «Flujo» bajo los proyectos, con lluvia y registro. En el iPhone no sale.
- [ ] En el Mac, una edición de Claude Code aparece en el panel como «Claude · Mac · edita <archivo>» con las líneas nuevas.
- [ ] Un commit subido a una rama de CHF_GAME (no `*-tmp`) aparece en menos de 1 min con autor, rama y líneas añadidas.
- [ ] Un informe de la nube (`faro-informa.py … --state run`) sale como «▶ <nombre> · <tarea>» una sola vez.
- [ ] Un archivo `.env` editado sale como «(privado: sin contenido)».

## Marcha atrás
`git apply -R` del mismo parche (o reinstalar la release v4.6.9) y quitar el bloque `hooks` de `~/.claude/settings.json`.
El gancho nunca bloquea a Claude Code: si Faro no contesta en 1,5 s, se calla.

## AVISOS.md (rama faro-buzon), entrada propuesta
```
## 2026-12-10 · Flujo en directo (v4.7.0)
- `GET /api/flujo?since=N` / `POST /api/flujo` (FLUJO en faro.py, 600 eventos en memoria). El panel es `web/flujo.js` y vive en
  `#flujo`, fuera de `#side` y `#proj`: no lo metas en renderSide/renderProjects, que repintan cada 2 s.
- Lo que informa ya sale como informe: `flujo_agentes` se salta los ids de REPORTS y los commits que solo tocan reports.json.
- Paleta: fondo `#0B1512`, código `#8FDCAE` (el verde «trabaja»), marcas con sus colores. Nada de verde neón.
```
