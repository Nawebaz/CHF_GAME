#!/usr/bin/env python3
"""Informa a Faro desde cualquier sesión en la nube. Solo datos genéricos: nada de clientes, correos ni contenido privado.
Uso (desde un clon de la rama faro-buzon):
  python3 faro-informa.py --id gta-pipeline --name "Claude · GTA" --state run --task "monta el panel 3D" \
      --project gta --action code --pct 40 --say "Empiezo el panel 3D"
  python3 faro-informa.py --id gta-pipeline --state ok --pct 100 --artifact "Panel GTA" --say "Hecho: panel publicado"
state: run (trabajando) · ok (terminado) · bad (falló).
action (solo una de estas): code, write, web, edit, think, obsidian, mail, system, skills. Lo demás va en --step.
--notes "10 Proyectos/Faro;Diario de decisiones" (+ --notes-kind read|write|new): notas de Obsidian que acabas de leer o
escribir, para que la oficina las encienda en el grafo (solo rutas de la bóveda, sin contenido).
Caducidad: cada envío marca como caducados (state bad + stale) los informes «run» de otros que llevan más de
max(ttl, expect, 24 h) sin noticias. No toca su at/src_at: es la hora de su última noticia real y Faro no los reimporta.
Solo barrer, sin informar: python3 faro-informa.py --caducar
"""
import argparse, datetime, json, os, re, subprocess, sys, time
p = argparse.ArgumentParser()
for a in ("id", "name", "state", "task", "project", "action", "step", "artifact", "say", "to", "brand", "notes", "notes-kind", "expert", "engine", "need", "desde", "hilo"): p.add_argument("--" + a)  # --engine: motor real; --need: qué necesitas de Nawe
p.add_argument("--pct", type=float); p.add_argument("--expect", type=int, help="segundos hasta tu siguiente noticia (si vas a estar un rato en un cálculo largo, dilo aquí)"); p.add_argument("--ttl", type=int, default=3600)
p.add_argument("--kind", choices=["run", "agent"], help="agent: sale como agente trabajando en la oficina; run: tarea de fondo")
p.add_argument("--caducar", action="store_true", help="solo barre los informes run abandonados y publica")
p.add_argument("--auto", action="store_true", help="lo usa faro-nube.py: aviso automático del hilo")
p.add_argument("--json", help='campos extra genéricos, p. ej. {"gta": {...}} (solo se admite "gta")')
a = p.parse_args()
if not a.id and not a.caducar: sys.exit("falta --id")
CADUCA_MIN = 24 * 3600   # suelo: nadie pasa un día entero sin informar estando en marcha

def caducar(d, ahora, salvo=None):
    """Informes en run sin noticias desde hace más de max(ttl, expect, 24 h): bad + stale, como hace Faro en el PC."""
    hechos = []
    for x in d:
        if x.get("id") == salvo or x.get("state") != "run": continue
        try: st = datetime.datetime.fromisoformat(x.get("src_at") or x.get("at"))
        except (TypeError, ValueError): continue
        if st.tzinfo is None: continue
        lim = max(CADUCA_MIN, *(v for v in (x.get("ttl"), x.get("expect")) if isinstance(v, (int, float)) and not isinstance(v, bool)))
        if (ahora - st).total_seconds() > lim:
            x["state"] = "bad"; x["stale"] = True; x["stale_at"] = ahora.isoformat(timespec="seconds"); hechos.append(x["id"])
    return hechos
ACT = {"code", "write", "web", "edit", "think", "obsidian", "mail", "system", "skills", "voice", "image", "anim", "model"}   # anim y model: quien anima o modela lo declara así
if a.action and a.action not in ACT:   # una frase no es una acción: va como paso
    a.step = a.step or a.action; a.action = None
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
_env = {**os.environ, "LC_ALL": "C"}   # mensajes de git en inglés
git = lambda *c: subprocess.run(["git", *c], capture_output=True, text=True, env=_env)
if not git("config", "user.name").stdout.strip():   # sin identidad el commit fallaba en silencio y se decía «informado»
    for k in ("GIT_AUTHOR", "GIT_COMMITTER"): _env.setdefault(k + "_NAME", "Faro informa"); _env.setdefault(k + "_EMAIL", "faro@localhost")
for intento in range(4):
    git("pull", "-q", "--rebase", "origin", "faro-buzon")
    d = json.load(open("reports.json")) if os.path.exists("reports.json") else []
    ahora = datetime.datetime.now(datetime.timezone.utc).astimezone()
    caducados = caducar(d, ahora, salvo=a.id)
    if a.caducar and not a.id:
        if not caducados: print("Nada que caducar"); break
        json.dump(d, open("reports.json", "w"), ensure_ascii=False, indent=1)
        git("add", "reports.json"); git("commit", "-qm", "Faro: caducar bad", "-m", "Caducados: " + ", ".join(caducados))
        if git("push", "-q", "origin", "HEAD:faro-buzon").returncode == 0: print("Caducados:", ", ".join(caducados)); break
        git("reset", "-q", "--hard", "origin/faro-buzon"); time.sleep(2 + intento * 2); continue
    r = next((x for x in d if x.get("id") == a.id), None)
    if r is None: r = {"id": a.id, "kind": "run", "cloud": True}; d.append(r)
    now = ahora.isoformat(timespec="seconds")
    upd = {k: v for k, v in {"name": a.name, "state": a.state, "task": a.task, "project": a.project, "action": a.action,
           "step": a.step, "pct": a.pct, "expect": a.expect, "brand": a.brand or ("claude" if a.name and "claude" in a.name.lower() else None), "ttl": a.ttl, "expert": a.expert, "engine": a.engine, "need": a.need}.items() if v is not None}
    if a.kind: r["kind"] = a.kind
    # 5.30.0: desde cuándo dura esta tanda y de qué hilo de la nube es, para que Faro una el aviso automático con el escrito a mano
    if a.state == "run":
        if a.desde: r["desde"] = a.desde
        else:
            try: callado = (ahora - datetime.datetime.fromisoformat(r.get("src_at") or r.get("at"))).total_seconds()
            except (TypeError, ValueError): callado = 9e9
            if r.get("state") != "run" or not r.get("desde") or callado > 3 * 3600: r["desde"] = now   # un «run» olvidado de ayer no es esta tanda
    hilo = a.hilo or re.sub(r"[^0-9A-Za-z]", "", os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID", ""))[-8:]
    if hilo: r["hilo"] = hilo
    if a.auto: r["auto"] = True
    if a.state == "run" and a.pct is None and (r.get("pct") or 0) >= 100: r.pop("pct")   # retoma el trabajo: el 100 % era de la tanda anterior
    r.update(upd); r["src_at"] = now; r["at"] = now; r["cloud"] = True  # Faro solo importa si cambia "at"
    if a.artifact: r["artifact"] = {"name": a.artifact}
    if a.json:
        extra = json.loads(a.json)
        if isinstance(extra, dict) and isinstance(extra.get("gta"), dict): r["gta"] = extra["gta"]
    if a.notes: r["notes"] = [x.strip() for x in a.notes.split(";") if x.strip()][:24]; r["notes_kind"] = a.notes_kind or "read"
    else: r.pop("notes", None); r.pop("notes_kind", None)
    if a.say: r["say"] = {"to": a.to or "Nawe", "text": a.say, "at": now}
    json.dump(d, open("reports.json", "w"), ensure_ascii=False, indent=1)
    git("add", "reports.json"); c = git("commit", "-qm", "Faro: %s %s" % (a.id, r.get("state", "")))
    if c.returncode != 0 and git("diff", "--cached", "--quiet").returncode != 0:
        sys.exit("No pude preparar el informe: " + (c.stderr or c.stdout).strip()[:200])
    if git("push", "-q", "origin", "HEAD:faro-buzon").returncode == 0:
        print("Faro informado:", a.id, r.get("state"))
        if caducados: print("De paso, caducados:", ", ".join(caducados))
        if r.get("state") == "ok": print("Recuerda: «ok» = sesión cerrada. Si sigues trabajando, vuelve a informar con --state run.")
        break
    git("reset", "-q", "--hard", "origin/faro-buzon"); time.sleep(2 + intento * 2)
else: sys.exit("No pude publicar el informe")
