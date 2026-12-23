#!/usr/bin/env python3
"""Vigía de Faro para el Mac: cuenta a Faro (en el PC) qué agente trabaja en el Mac y en qué, además de su CPU, RAM y gráfica.
Desde 2026.12.02: mira qué procesos gastan gráfica o CPU, sube por su árbol hasta el agente que los lanzó (Hermes, Codex,
Claude Code) y lo envía como ficha («Hermes · Mac · genera voz «secreto-loro_es» · gráfica 97 %»). Así la oficina enseña
quién calienta el Mac y con qué, aunque ese agente no informe por su cuenta.
Instalar (una vez):  python3 mac-vigia.py --instalar          Quitar:  python3 mac-vigia.py --quitar
Lee ~/.codex/sessions (si Codex trabaja y en qué) y el uso de CPU, RAM y gráfica del Mac (cada 3 s). Se actualiza solo una vez por hora."""
import json, os, re, shutil, subprocess, sys, time, urllib.request
FARO = os.environ.get("FARO_URL", "http://iceland:8787")
FAROS = [FARO] + [u for u in ("http://iceland:8787", "http://192.168.18.108:8787") if u != FARO]
HOME = os.path.expanduser("~")
DEST = os.path.join(HOME, "Library", "Application Support", "FaroVigia")
PLIST = os.path.join(HOME, "Library", "LaunchAgents", "com.faro.vigia.plist")
ACT = [("apply_patch", "code", "edita código"), ("web_search", "web", "busca en la web"), ("update_plan", "think", "planifica"),
       ("shell", "system", "ejecuta comandos"), ("exec_command", "system", "ejecuta comandos")]

def estado(root=os.path.join(HOME, ".codex", "sessions")):
    newest = None
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if fn.endswith(".jsonl"):
                fp = os.path.join(dp, fn); m = os.path.getmtime(fp)
                if not newest or m > newest[0]: newest = (m, fp)
    if not newest: return None
    age = time.time() - newest[0]
    with open(newest[1], "rb") as f:
        head = f.read(40000).decode("utf-8", "replace").splitlines()
        f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 60000)); tail = f.read().decode("utf-8", "replace").splitlines()
    # 2026.12.23: manda su registro. Un turno abierto cuenta aunque piense minutos sin escribir (10 como mucho).
    turno = next((m.group(1) for m in (re.search(r'"type"\s*:\s*"(task_started|turn_started|task_complete|turn_complete|turn_aborted)"', l) for l in reversed(tail)) if m), None)
    busy = (age < 600 if turno.endswith("started") else False) if turno else age < 120
    task = ""
    for ln in head:
        if '"role": "user"' in ln or '"role":"user"' in ln or "user_message" in ln:
            m = re.search(r'"(?:text|message)"\s*:\s*"((?:[^"\\]|\\.){8,})"', ln)
            if m and not m.group(1).startswith("<"):
                task = json.loads('"%s"' % m.group(1))[:70]; break
    action, label = None, ""
    for ln in reversed(tail[-80:]):
        hit = next(((a, l) for k, a, l in ACT if '"%s"' % k in ln), None)
        if hit: action, label = hit; break
    return {"id": "codex-mac", "kind": "agent", "name": "Codex · Mac", "brand": "gpt", "state": "run" if busy else "ok",
            "action": action if busy else None, "ttl": 300,
            "task": ((label + " · ") if busy and label else "") + (task or ("activo" if busy else "sin actividad reciente"))}

def enviar(r):
    err = None
    for u in FAROS:  # Tailscale primero; la IP de casa como reserva
        try:
            req = urllib.request.Request(u + "/api/report", data=json.dumps(r).encode(), headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=5).read(); return
        except Exception as e: err = e
    raise err

def _run(cmd, t=4):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=t).stdout
    except Exception: return ""

def _top_ahora(ncpu):
    """CPU real de este segundo con «top» (la 1.ª muestra de top es la media desde el arranque: se usa la 2.ª)."""
    out = _run(["top", "-l", "2", "-s", "1", "-n", "8", "-o", "cpu", "-stats", "command,cpu"], 6)
    parts = out.split("Processes:")
    if len(parts) < 3: return None, []
    last = parts[-1]; m = re.search(r"CPU usage:.*?([\d.]+)% idle", last)
    if not m: return None, []
    procs, on = [], False
    for ln in last.splitlines():
        if ln.strip().startswith("COMMAND"): on = True; continue
        if on and ln.strip():
            p = ln.rsplit(None, 1)
            try: procs.append((float(p[1]), 0, p[0].strip()))
            except (ValueError, IndexError): pass
    return round(max(0.0, 100 - float(m.group(1))), 1), procs

def maquina():
    """CPU, RAM y gráfica del Mac sin sudo: ps, vm_stat/sysctl e ioreg (Apple Silicon da el uso de la GPU ahí)."""
    ncpu = os.cpu_count() or 1
    cpu, procs = _top_ahora(ncpu)
    if cpu is None:   # respaldo: «ps» da medias de un minuto, se mueve despacio
        for ln in _run(["ps", "-Ao", "pcpu=,rss=,comm="]).splitlines():
            p = ln.split(None, 2)
            if len(p) == 3:
                try: procs.append((float(p[0]), int(p[1]), os.path.basename(p[2])))
                except ValueError: pass
        cpu = min(100.0, sum(x[0] for x in procs) / ncpu)
    total = int((_run(["sysctl", "-n", "hw.memsize"]).strip() or "0"))
    vm = _run(["vm_stat"]); pg = int((re.search(r"page size of (\d+)", vm) or [0, 16384])[1])
    get = lambda k: int((re.search(k + r":\s+(\d+)", vm) or [0, 0])[1])
    used = (get("Pages active") + get("Pages wired down") + get("Pages occupied by compressor")) * pg
    io = _run(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"])
    g = re.search(r'"Device Utilization %"\s*=\s*(\d+)', io); gm = re.search(r'"In use system memory"\s*=\s*(\d+)', io)
    top = sorted(procs, reverse=True)[:5]
    t_cpu = temperatura()
    return {"name": "Mac", "gpu_temp": _TEMP.get("gpu"), "kind": "mac", "cpu": round(cpu, 1), "ncpu": ncpu,
            "ram": round(used / total * 100, 1) if total else None, "ram_gb": round(used / 2**30, 1), "ram_total_gb": round(total / 2**30, 1),
            "gpu": int(g.group(1)) if g else None, "vram_gb": round(int(gm.group(1)) / 2**30, 1) if gm else None, "cpu_temp": t_cpu, "vigia": VIGIA_V, "temp_diag": _TEMP.get("diag"),
            "top": [{"name": n[:28], "cpu": round(c / ncpu, 1)} for c, _, n in top if c > 1],
            "fans": ventiladores(), "fan_diag": _FAN.get("diag")}

VIGIA_V = "2026.12.23"
TEMP_PY = r"""
import ctypes, ctypes.util, sys
def lib(n):
    for p in (ctypes.util.find_library(n), "/System/Library/Frameworks/%s.framework/%s" % (n, n)):
        try:
            if p: return ctypes.cdll.LoadLibrary(p)
        except OSError: pass
    raise OSError("no carga " + n)
IO = lib('IOKit'); CF = lib('CoreFoundation')
vp = ctypes.c_void_p
CF.CFStringCreateWithCString.restype = vp; CF.CFStringCreateWithCString.argtypes = [vp, ctypes.c_char_p, ctypes.c_uint32]
CF.CFNumberCreate.restype = vp; CF.CFNumberCreate.argtypes = [vp, ctypes.c_long, vp]
CF.CFDictionaryCreate.restype = vp; CF.CFDictionaryCreate.argtypes = [vp, ctypes.POINTER(vp), ctypes.POINTER(vp), ctypes.c_long, vp, vp]
CF.CFArrayGetCount.restype = ctypes.c_long; CF.CFArrayGetCount.argtypes = [vp]
CF.CFArrayGetValueAtIndex.restype = vp; CF.CFArrayGetValueAtIndex.argtypes = [vp, ctypes.c_long]
IO.IOHIDEventSystemClientCreate.restype = vp; IO.IOHIDEventSystemClientCreate.argtypes = [vp]
IO.IOHIDEventSystemClientSetMatching.argtypes = [vp, vp]
IO.IOHIDEventSystemClientCopyServices.restype = vp; IO.IOHIDEventSystemClientCopyServices.argtypes = [vp]
IO.IOHIDServiceClientCopyEvent.restype = vp; IO.IOHIDServiceClientCopyEvent.argtypes = [vp, ctypes.c_int64, ctypes.c_int32, ctypes.c_int64]
IO.IOHIDEventGetFloatValue.restype = ctypes.c_double; IO.IOHIDEventGetFloatValue.argtypes = [vp, ctypes.c_int32]
IO.IOHIDServiceClientCopyProperty.restype = vp; IO.IOHIDServiceClientCopyProperty.argtypes = [vp, vp]
CF.CFStringGetCString.restype = ctypes.c_bool; CF.CFStringGetCString.argtypes = [vp, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
CF.CFGetTypeID.restype = ctypes.c_ulong; CF.CFGetTypeID.argtypes = [vp]; CF.CFStringGetTypeID.restype = ctypes.c_ulong
s = lambda t: CF.CFStringCreateWithCString(None, t, 0x08000100)
def num(v): x = ctypes.c_int32(v); return CF.CFNumberCreate(None, 3, ctypes.byref(x))
keys = (vp * 2)(s(b'PrimaryUsagePage'), s(b'PrimaryUsage')); vals = (vp * 2)(num(0xff00), num(5))
cb = lambda n: ctypes.addressof(ctypes.c_char.in_dll(CF, n))
d = CF.CFDictionaryCreate(None, keys, vals, 2, cb('kCFTypeDictionaryKeyCallBacks'), cb('kCFTypeDictionaryValueCallBacks'))
def nombre(svc):
    try:
        p = IO.IOHIDServiceClientCopyProperty(svc, s(b'Product')); buf = ctypes.create_string_buffer(128)
        return buf.value.decode('utf-8', 'replace') if p and CF.CFGetTypeID(p) == CF.CFStringGetTypeID() and CF.CFStringGetCString(p, buf, 128, 0x08000100) else ''
    except Exception: return ''
c = IO.IOHIDEventSystemClientCreate(None); IO.IOHIDEventSystemClientSetMatching(c, d); sv = IO.IOHIDEventSystemClientCopyServices(c); pares = []; ne = 0
n = CF.CFArrayGetCount(sv) if sv else 0
for i in range(n):
    svc = CF.CFArrayGetValueAtIndex(sv, i); e = IO.IOHIDServiceClientCopyEvent(svc, 15, 0, 0)
    if e:
        ne += 1; pares.append([nombre(svc), round(IO.IOHIDEventGetFloatValue(e, 15 << 16), 1)])
sys.stderr.write('cliente=%s servicios=%d eventos=%d con_nombre=%d' % (bool(c), n, ne, sum(1 for x in pares if x[0])))
import json; print(json.dumps(pares))
"""
# Ventiladores del Mac (2026.12.03b): rpm reales del SMC (FNum, F0Ac, F0Mn, F0Mx…), sin sudo, en un proceso aparte como la temperatura.
FAN_PY = r"""
import ctypes, ctypes.util, struct, sys, json
IO = ctypes.cdll.LoadLibrary(ctypes.util.find_library('IOKit') or '/System/Library/Frameworks/IOKit.framework/IOKit')
vp, u32 = ctypes.c_void_p, ctypes.c_uint32
IO.IOServiceMatching.restype = vp; IO.IOServiceMatching.argtypes = [ctypes.c_char_p]
IO.IOServiceGetMatchingService.restype = u32; IO.IOServiceGetMatchingService.argtypes = [u32, vp]
IO.IOServiceOpen.restype = ctypes.c_int; IO.IOServiceOpen.argtypes = [u32, u32, u32, ctypes.POINTER(u32)]
IO.IOConnectCallStructMethod.restype = ctypes.c_int; IO.IOConnectCallStructMethod.argtypes = [u32, u32, vp, ctypes.c_size_t, vp, ctypes.POINTER(ctypes.c_size_t)]
IO.IOServiceClose.argtypes = [u32]
task = u32.in_dll(ctypes.CDLL(None), 'mach_task_self_')
svc = IO.IOServiceGetMatchingService(0, IO.IOServiceMatching(b'AppleSMC')); conn = u32()
r = IO.IOServiceOpen(svc, task, 0, ctypes.byref(conn))
if r != 0: sys.stderr.write('smc_open=%d svc=%d' % (r, svc)); print('{}'); sys.exit(0)
def call(b):
    ib = ctypes.create_string_buffer(bytes(b), 80); ob = ctypes.create_string_buffer(80); n = ctypes.c_size_t(80)
    k = IO.IOConnectCallStructMethod(conn.value, 2, ib, 80, ob, ctypes.byref(n))
    return k, ob.raw
def leer(clave):
    b = bytearray(80); struct.pack_into('<I', b, 0, int.from_bytes(clave.encode(), 'big')); b[42] = 9
    k, o = call(b)
    if k or o[40]: return None
    size = struct.unpack_from('<I', o, 28)[0]; tipo = struct.pack('>I', struct.unpack_from('<I', o, 32)[0]).decode('latin-1')
    b = bytearray(80); struct.pack_into('<I', b, 0, int.from_bytes(clave.encode(), 'big')); struct.pack_into('<I', b, 28, size); b[42] = 5
    k, o = call(b)
    if k or o[40]: return None
    d = o[48:48 + size]
    if tipo == 'flt ' and size >= 4: return struct.unpack('<f', d[:4])[0]
    if tipo == 'fpe2' and size >= 2: return ((d[0] << 8) | d[1]) / 4.0
    if tipo.startswith('ui') or tipo.startswith('si'): return int.from_bytes(d, 'big' if tipo != 'ui8 ' else 'little')
    return None
n = leer('FNum'); fans = []
for i in range(int(n or 0)):
    ac, mn, mx = leer('F%dAc' % i), leer('F%dMn' % i), leer('F%dMx' % i)
    if ac is not None: fans.append({'rpm': int(round(ac)), 'min': int(round(mn or 0)), 'max': int(round(mx or 0))})
IO.IOServiceClose(conn.value)
sys.stderr.write('smc FNum=%s leidos=%d' % (n, len(fans)))
print(json.dumps(fans))
"""
_FAN = {"fallos": 0, "v": None, "t": 0.0, "diag": None}
def ventiladores():
    """[{name, rpm, min, max}] de los ventiladores del Mac (el SMC), o None; tras tres fallos seguidos deja de intentarlo."""
    if _FAN["fallos"] >= 3: return None
    if time.time() - _FAN["t"] < 9: return _FAN["v"]
    _FAN["t"] = time.time()
    try:
        r = subprocess.run([sys.executable, "-c", FAN_PY], capture_output=True, text=True, timeout=5)
        _FAN["diag"] = ("rc=%s " % r.returncode + (r.stderr.strip().splitlines() or [""])[-1])[:160]
        f = json.loads(r.stdout.strip() or "[]")
        _FAN["v"] = [{"name": "Ventilador %d" % (i + 1), **x} for i, x in enumerate(f)] if isinstance(f, list) and f else None
        _FAN["fallos"] = 0 if _FAN["v"] else _FAN["fallos"] + 1
    except Exception as e: _FAN["fallos"] += 1; _FAN["v"] = None; _FAN["diag"] = repr(e)[:160]
    return _FAN["v"]

_TEMP = {"fallos": 0, "v": None, "gpu": None, "t": 0.0, "diag": None}
SENS_CPU = ("pACC MTR", "eACC MTR", "PMU tdie", "SOC MTR")
SENS_GPU = ("GPU MTR",)
SENS_NO = ("tcal", "battery", "gas gauge", "nand")   # «PMU tcal» es de calibración: ~51,8 °C fijo, no mide el chip

def elegir(pares):
    """(nombre, °C) de cada sensor HID → (CPU, GPU). CPU: lo más caliente de núcleos y troquel; GPU: lo más caliente de la gráfica.
    Fuera calibración, batería y NAND. Si macOS no da nombres, lo más caliente de todo (como antes)."""
    ok = [(str(n or ""), float(v)) for n, v in pares if v is not None and 10 < float(v) < 125]
    if not any(n for n, _ in ok):
        return (round(max(v for _, v in ok)) if ok else None, None, "sin nombres")
    ok = [(n, v) for n, v in ok if not any(b in n.lower() for b in SENS_NO)]
    cpu = [(v, n) for n, v in ok if n.startswith(SENS_CPU)] or [(v, n) for n, v in ok if not (n.startswith(SENS_GPU) or "gpu" in n.lower())]
    gpu = [(v, n) for n, v in ok if n.startswith(SENS_GPU) or "gpu" in n.lower()]
    c, g = (max(cpu) if cpu else None), (max(gpu) if gpu else None)
    return (round(c[0]) if c else None, round(g[0]) if g else None, "cpu=%s gpu=%s" % (c[1] if c else "-", g[1] if g else "-"))
def resumen(pares, ancho=170):
    """Familias de sensores (nombre sin el número final) con cuántos hay y su máximo, en páginas que caben en temp_diag."""
    fam = {}
    for n, v in pares:
        k = re.sub(r"\s*\d+$", "", str(n or "?"))[:24]; c, m = fam.get(k, (0, 0.0)); fam[k] = (c + 1, max(m, float(v or 0)))
    items = ["%s×%d %.0f" % (k, c, m) for k, (c, m) in sorted(fam.items())]
    pags, cur = [], ""
    for it in items:
        if cur and len(cur) + len(it) + 2 > ancho: pags.append(cur); cur = it
        else: cur = (cur + "; " + it) if cur else it
    if cur: pags.append(cur)
    return pags

def temperatura():
    """Lo más caliente del chip (Apple Silicon), sin sudo: sensores HID del sistema. Va en un proceso aparte para que,
    si en algún macOS falla, no se lleve por delante al vigía; tras tres fallos seguidos deja de intentarlo."""
    if _TEMP["fallos"] >= 3: return None
    if time.time() - _TEMP["t"] < 9: return _TEMP["v"]
    _TEMP["t"] = time.time()
    try:
        r = subprocess.run([sys.executable, "-c", TEMP_PY], capture_output=True, text=True, timeout=5); out = r.stdout.strip()
        _TEMP["diag"] = ("py%d.%d rc=%s " % (sys.version_info[0], sys.version_info[1], r.returncode) + (r.stderr.strip().splitlines() or [""])[-1])[:200]
        cpu, gpu, quien = elegir(json.loads(out))
        _TEMP["v"], _TEMP["gpu"] = cpu, gpu; _TEMP["fallos"] = 0 if cpu else _TEMP["fallos"] + 1
        _TEMP["diag"] = (_TEMP["diag"] + " " + quien)[:200]
    except Exception as e: _TEMP["fallos"] += 1; _TEMP["v"] = _TEMP["gpu"] = None; _TEMP["diag"] = ((_TEMP.get("diag") or "") + " | " + repr(e))[:200]
    return _TEMP["v"]

def enviar_maquina(m):
    for u in FAROS:
        try:
            req = urllib.request.Request(u + "/api/machine", data=json.dumps(m).encode(), headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=4).read(); return
        except Exception: pass

URL_YO = "https://raw.githubusercontent.com/Nawebaz/CHF_GAME/faro-buzon/mac-vigia.py"
def autoactualizar():
    """Una vez por hora: si hay una versión nueva del vigía en el buzón de Faro, se reemplaza y se reinicia (launchd lo vuelve a lanzar)."""
    try:
        nuevo = urllib.request.urlopen(URL_YO + "?t=%d" % time.time(), timeout=15).read()
        yo = os.path.abspath(__file__)
        if nuevo and nuevo != open(yo, "rb").read():
            compile(nuevo, "vigia.py", "exec")
            with open(yo + ".tmp", "wb") as f: f.write(nuevo)
            os.replace(yo + ".tmp", yo); print("vigía actualizado; reinicio", flush=True); sys.exit(0)
    except SystemExit: raise
    except Exception as e: print("autoactualización:", e, flush=True)

# ───────── quién trabaja en el Mac y en qué ─────────
SISTEMA = re.compile(r"^(WindowServer|kernel_task|mds\w*|mdworker\w*|logd|launchd|backupd|corespotlightd|spotlightknowledged|"   # 2026.12.04: también
                     r"photoanalysisd\S*|mediaanalysisd\S*|photolibraryd|cloudd|bird|fileproviderd|syncthing|Finder|Dock|coreaudiod|"     # sus variantes
                     r"suggestd|triald|softwareupdated|nsurlsessiond|XprotectService|syspolicyd|trustd|vigia\.py)$", re.I)        # (mediaanalysisd-access…)
AGENTES = [(re.compile(r"hermes", re.I), "Hermes", "hermes"), (re.compile(r"(^|/)codex\b|codex app-server|Codex\.app", re.I), "Codex", "gpt"),
           (re.compile(r"(^|/)claude(\s|$)|claude-code|Claude\.app", re.I), "Claude Code", "claude")]
QUE = [(r"whisper", "transcribe"), (r"tts|qwen3.?tts|xtts|f5.?tts|voz|voice|rubberband", "genera voz"), (r"ollama|llama[-_.]?server|runner|mlx_lm", "modelo local"),
       (r"lora|kohya|train|entren", "entrena"), (r"comfy", "ComfyUI"), (r"ffmpeg", "procesa vídeo"), (r"render|playwright|chrome.*headless", "renderiza")]
ARCHIVO = re.compile(r"""(?:^|[\s='"])((?:/|~)[^'"\s]*?([^/'"\s]+?)(?:\.(?:mp4|mov|mkv|m4v|wav|mp3|m4a|flac|png|jpg|jpeg|json|jsonl|md|txt|srt|safetensors|gguf))?)(?=$|[\s'"])""")
_GPU_PREV = {}

def gpu_por_pid():
    """Tiempo de gráfica acumulado por proceso (ns), sin sudo: ioreg da «accumulatedGPUTime» en cada cliente de Metal."""
    io = _run(["ioreg", "-r", "-c", "AGXDeviceUserClient", "-d", "1", "-w", "0"], 6); out = {}
    for trozo in io.split("+-o ")[1:]:
        m = re.search(r'"IOUserClientCreator"\s*=\s*"pid (\d+),', trozo)
        if m: out[int(m.group(1))] = out.get(int(m.group(1)), 0) + sum(int(x) for x in re.findall(r'"accumulatedGPUTime"\s*=\s*(\d+)', trozo))
    return out

def gpu_pct():
    t, cur, out = time.time(), gpu_por_pid(), {}
    for pid, ns in cur.items():
        prev = _GPU_PREV.get(pid)
        if prev and t > prev[1]: out[pid] = min(100.0, max(0.0, (ns - prev[0]) / 1e9 / (t - prev[1]) * 100))
        _GPU_PREV[pid] = (ns, t)
    for pid in list(_GPU_PREV):
        if pid not in cur: _GPU_PREV.pop(pid, None)
    return out

def procesos():
    P = {}
    for ln in _run(["ps", "-Ao", "pid=,ppid=,pcpu=,command="], 5).splitlines():
        p = ln.split(None, 3)
        if len(p) == 4:
            try: P[int(p[0])] = {"ppid": int(p[1]), "cpu": float(p[2]), "cmd": p[3]}
            except ValueError: pass
    return P

def hermes_sesion(db=os.path.join(HOME, ".hermes", "state.db")):
    """Título de la sesión de Hermes más reciente (solo lectura)."""
    if not os.path.exists(db): return ""
    try:
        import sqlite3, urllib.parse
        con = sqlite3.connect("file:%s?mode=ro" % urllib.parse.quote(db), uri=True, timeout=2)
        try:
            cols = [r[1] for r in con.execute("PRAGMA table_info(sessions)")]
            if "title" not in cols: return ""
            r = con.execute("SELECT title FROM sessions ORDER BY rowid DESC LIMIT 1").fetchone()
        finally: con.close()
        return re.sub(r"\s+", " ", (r[0] if r and r[0] else "")).strip()[:60]
    except Exception: return ""

def describir(pid, P):
    """(agente, marca, qué hace, archivo) de un proceso, subiendo por sus padres hasta el agente que lo lanzó."""
    cmd = P[pid]["cmd"]; agente = marca = None; q, cadena = pid, []
    for _ in range(20):
        if q not in P: break
        cadena.append(P[q]["cmd"])
        hit = next(((a, b) for rx, a, b in AGENTES if rx.search(P[q]["cmd"][:400])), None)
        if hit: agente, marca = hit; break
        q = P[q]["ppid"]
    texto = " ".join(cadena[:3]).lower()
    que = next((v for k, v in QUE if re.search(k, texto)), None)
    if not que:
        m = re.search(r"([\w.-]+\.py)\b", cmd); que = ("ejecuta " + m.group(1)) if m else os.path.basename(cmd.split()[0])[:24]
    arch = [a for a in ARCHIVO.findall(cmd) if not re.search(r"/(bin|lib|Library|Frameworks|site-packages|\.venv|venv)/", a[0])]
    archivo = arch[-1][1] if arch else ""
    return agente, marca, que, archivo

RVC = re.compile(r"applio|\brvc\b|voces-noche|voces-entreno|infer/modules/train|rvc/train", re.I)
def cwd_de(pid):
    """Carpeta de trabajo de un proceso (lsof, sin sudo), o ''."""
    out = _run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], 3)
    return next((l[1:] for l in out.splitlines() if l.startswith("n")), "")

def es_entreno_voces(pid, P):
    """¿Es el entreno nocturno de voces (Applio/RVC, launchd com.nawe.voces-noche)? Mira el proceso, sus padres y su carpeta."""
    q, cadena = pid, []
    for _ in range(6):
        if q not in P: break
        cadena.append(P[q]["cmd"][:400]); q = P[q]["ppid"]
    return bool(RVC.search(" ".join(cadena)) or RVC.search(cwd_de(pid)))

def proyecto_de(texto):
    t = texto.lower()
    for k, v in (("pandora", "Escuela de dibujo"), ("anime", "Escuela de dibujo"), ("escuela", "Escuela de dibujo"),
                 ("gta", "gta"), ("secreto", "gta"), ("chf", "chf"), ("mimo", "plantas")):
        if k in t: return v
    return "agentes"

# El Animador (2026.12.03, Faro 4.6.0): si algo modela o anima en el Mac, sale su ficha en la nave de todos los dispositivos, como en el PC.
ANIM = [(re.compile(rx, re.I), que, lote) for rx, que, lote in (
    (r"(^|[/ ])blender\S*(\s.*)?\s(-b\b|--background)", "renderiza en Blender", True),
    (r"Blender\.app|(^|[/ ])blender(\s|$)", "modela en Blender", False),
    (r"\.blend\b|\bbpy\b", "renderiza en Blender", True),
    (r"hunyuan3d|triposr|trellis|instantmesh|wonder3d|stable-fast-3d|\bsf3d\b", "modela en 3D", True),
    (r"taller\.mjs|animacion\.js|claudeanimationbase|p5\.brush|\banime\b|cabasheros|taller-dibujo|[/_-]ep\d+([/_.-]|$)", "anima en código", True),
    (r"remotion", "anima con Remotion", True), (r"hyperframes", "anima con HyperFrames", True),
    (r"Krita\.app|OpenToonz|Synfig|Pencil2D|Moho|Cinema 4D|Maya\.app|Houdini|ZBrush|Toon Boom|Live2D|Spine\.app", "dibuja y anima", False))]

RENDER_RX = re.compile(r"render|playwright|chrome.*headless", re.I)
ANIM_CTX = re.compile(r"cabasheros|corto|anime|taller|animaci|\.blend|\bbpy\b", re.I)

def animador_mac(P, G, gpu_maquina=None):
    """(ficha del Animador o None, pids que son suyos con todo su árbol)."""
    hijos = {}
    for q, pr in P.items(): hijos.setdefault(pr["ppid"], []).append(q)
    suyos, ques, cpu, g, texto, quien = set(), [], 0.0, 0.0, "", None
    for pid, pr in P.items():
        if pid in suyos or pid == os.getpid(): continue
        hit = next(((que, lote) for rx, que, lote in ANIM if rx.search(pr["cmd"][:600])), None)
        if not hit and pr["cpu"] >= 30 and RENDER_RX.search(pr["cmd"][:300]):   # 2026.12.03c: un render pesado del corto o del taller
            ctx, q, n = pr["cmd"][:300], pr["ppid"], 0
            while q in P and n < 8: ctx += " " + P[q]["cmd"][:200]; q = P[q]["ppid"]; n += 1
            if ANIM_CTX.search(ctx) or ANIM_CTX.search(cwd_de(pid)): hit = ("anima y renderiza", True)
        if not hit: continue
        arbol, pila = set(), [pid]
        while pila:
            q = pila.pop()
            if q not in arbol: arbol.add(q); pila.extend(hijos.get(q, ()))
        c = sum(P[q]["cpu"] for q in arbol if q in P)
        if not hit[1] and c < 5: continue   # una app de ventana abierta y quieta no cuenta
        suyos |= arbol; cpu += c; g += sum(G.get(q, 0) for q in arbol)
        if hit[0] not in ques: ques.append(hit[0])
        agente, _m, _q, _a = describir(pid, P); quien = quien or agente
        q, n = pr["ppid"], 0
        while q in P and n < 8: texto += " " + P[q]["cmd"][:200]; q = P[q]["ppid"]; n += 1
        texto += " " + pr["cmd"][:300] + " " + cwd_de(pid)
    if not ques: return None, suyos
    t = texto.lower(); para = proy = None
    for k, pr_, txt in (("gta", "GTA VI", "para los vídeos de GTA VI"), ("chf", "CHF", "para CHF"), ("mimo", "Mimo", "para Mimo"), ("anime", "Escuela de dibujo", "para el anime")):
        if k in t: proy, para = pr_, txt; break
    uso = " · ".join(x for x in (("CPU %d %%" % cpu) if cpu >= 1 else "", ("gráfica %d %%" % g) if g >= 1 else (("gráfica del Mac %d %%" % gpu_maquina) if gpu_maquina else "")) if x)
    que = " y ".join(ques); que = que[:1].upper() + que[1:]
    return ({"id": "animador:mac", "kind": "agent", "name": "Animador · Mac", "brand": "animador", "state": "run", "action": "anim",
             "project": proy or "Escuela de dibujo", "task": (que + ((" · " + uso) if uso else ""))[:160],
             "step": " · ".join(x for x in (para, ("lo lanzó " + quien) if quien else None) if x) or None, "ttl": 60}, suyos)

CLAUDE_VERBO = {"Bash": ("system", "ejecuta una orden"), "Edit": ("code", "edita"), "Write": ("code", "escribe"), "MultiEdit": ("code", "edita"), "Read": ("code", "lee"),
                "Grep": ("code", "busca en el código"), "Glob": ("code", "busca archivos"), "WebSearch": ("web", "busca en la web"), "WebFetch": ("web", "lee una página web"),
                "Task": ("think", "reparte trabajo a ayudantes"), "Agent": ("think", "reparte trabajo a ayudantes")}
def claude_mac(root=os.path.join(HOME, ".claude", "projects"), ahora=None):
    """2026.12.23: Claude Code piensa en la nube y casi no gasta CPU, así que no salía. Se lee el final de su registro más reciente:
    turno abierto = trabaja. Solo sale qué hace, la carpeta y el título; nunca mensajes, órdenes ni rutas."""
    ahora = ahora or time.time(); cand = []
    try:
        for d in os.scandir(root):
            if d.is_dir(): cand += [(e.stat().st_mtime, e.path) for e in os.scandir(d.path) if e.name.endswith(".jsonl") and not e.name.startswith("agent-")]
    except OSError: return None
    for m, fp in sorted(cand, reverse=True)[:4]:
        if ahora - m > 1800: break
        with open(fp, "rb") as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 262144)); lineas = f.read().decode("utf-8", "replace").splitlines()
        cwd = titulo = ""; fin = None; pend = {}; ult = ("think", "piensa")
        for ln in lineas:
            try: j = json.loads(ln)
            except ValueError: continue
            if not isinstance(j, dict): continue
            cwd = j.get("cwd") or cwd; tp = j.get("type")
            if tp in ("ai-title", "custom-title", "summary"): titulo = str(j.get("customTitle") or j.get("aiTitle") or j.get("summary") or "") or titulo
            if tp not in ("user", "assistant") or j.get("isSidechain") or j.get("isMeta"): continue
            msg = j.get("message") if isinstance(j.get("message"), dict) else {}; c = msg.get("content")
            c = [b for b in c if isinstance(b, dict)] if isinstance(c, list) else [{"type": "text", "text": str(c or "")}]
            if tp == "assistant":
                fin = msg.get("stop_reason") in ("end_turn", "stop_sequence")
                for b in c:
                    if b.get("type") != "tool_use": continue
                    fin = False; act, v = CLAUDE_VERBO.get(b.get("name"), ("system", "usa un conector") if str(b.get("name")).startswith("mcp__") else ("think", "trabaja"))
                    fp2 = os.path.basename(str((b.get("input") or {}).get("file_path") or ""))
                    if fp2: v += " un archivo privado" if re.search(r"\.env|secret|credential|token|passw|\.(pem|key|p12)$", fp2, re.I) else " " + fp2[:40]
                    pend[b.get("id")] = ult = (act, v)
            else:
                res = [b.get("tool_use_id") for b in c if b.get("type") == "tool_result"]
                for i in res: pend.pop(i, None)
                fin = any(str(b.get("text") or "").startswith("[Request interrupted") for b in c)
                if fin or not res: pend, ult = {}, ("think", "piensa")
        if fin is None or fin or ahora - m > (1800 if pend else 300): continue
        carpeta = os.path.basename(cwd.rstrip("/")); titulo = re.sub(r"\s+", " ", titulo).strip()[:56]
        return {"id": "mac-trabajo-claude-code", "kind": "agent", "name": "Claude Code · Mac", "brand": "claude", "state": "run", "action": ult[0],
                "project": proyecto_de(carpeta + " " + titulo), "ttl": 60,
                "task": " · ".join(x for x in (ult[1][:1].upper() + ult[1][1:], ("en " + carpeta) if carpeta else "", ("«%s»" % titulo) if titulo else "") if x)[:160]}
    return None

def hermes_mac(db=os.path.join(HOME, ".hermes", "state.db"), ahora=None):
    """Hermes también piensa fuera: trabaja si tiene un turno en curso o una sesión sin cerrar con actividad en los últimos 2 min."""
    if not os.path.exists(db): return None
    import sqlite3, urllib.parse; ahora = ahora or time.time()
    def seg(v):
        try: v = float(v); return v / 1000 if v > 1e12 else v
        except (TypeError, ValueError): pass
        try:
            from datetime import datetime; d = datetime.fromisoformat(str(v).replace("Z", "+00:00")); return (d if d.tzinfo else d.astimezone()).timestamp()
        except ValueError: return 0
    con = sqlite3.connect("file:%s?mode=ro" % urllib.parse.quote(db), uri=True, timeout=2)
    try:
        cols = lambda tb: [r[1] for r in con.execute("PRAGMA table_info(%s)" % tb)]
        sc, lc = cols("sessions"), cols("session_turn_leases")
        quiero = [c for c in ("id", "title", "ended_at", "last_activity_at", "updated_at") if c in sc]
        if "id" not in quiero: return None
        filas = [dict(zip(quiero, r)) for r in con.execute("SELECT %s FROM sessions ORDER BY rowid DESC LIMIT 30" % ", ".join(quiero))]
        turno = {i for i, ex in con.execute("SELECT session_id, expires_at FROM session_turn_leases") if seg(ex) > ahora} if {"session_id", "expires_at"} <= set(lc) else set()
    finally: con.close()
    for r in filas:
        if r["id"] in turno or (not r.get("ended_at") and ahora - (seg(r.get("last_activity_at")) or seg(r.get("updated_at"))) < 120):
            t = re.sub(r"\s+", " ", str(r.get("title") or "")).strip()[:56]
            return {"id": "mac-trabajo-hermes", "kind": "agent", "name": "Hermes · Mac", "brand": "hermes", "state": "run", "action": "think", "project": proyecto_de(t),
                    "task": "Trabaja" + (" · «%s»" % t if t else ""), "ttl": 60}
    return None

def trabajo_mac(gpu_maquina=None):
    """Fichas para Faro de lo que trabaja en el Mac: una por agente (o una «Mac · proceso» si nadie lo lanzó)."""
    P, G = procesos(), gpu_pct(); fichas = {}
    def peso(pid): return G.get(pid, 0) * 2 + P[pid]["cpu"]
    try: anim, suyos = animador_mac(P, G, gpu_maquina)
    except Exception as e: print("animador:", e, flush=True); anim, suyos = None, set()
    if anim: fichas["animador"] = anim
    cand = [pid for pid in P if not SISTEMA.match(os.path.basename(P[pid]["cmd"].split()[0]) if P[pid]["cmd"] else "x")
            and pid != os.getpid() and pid not in suyos and (G.get(pid, 0) >= 10 or P[pid]["cpu"] >= 40)]
    if not G and (gpu_maquina or 0) >= 60:   # macOS sin datos por proceso: lo que tenga pinta de usar la gráfica
        cand += [pid for pid in P if re.search(r"whisper|tts|mlx|torch|ollama|llama|comfy", P[pid]["cmd"], re.I) and pid not in cand]
    for pid in sorted(cand, key=peso, reverse=True)[:4]:
        if "voces" not in fichas and es_entreno_voces(pid, P):   # entreno nocturno de voces: ficha propia (2-dic)
            g = G.get(pid); c = P[pid]["cpu"]
            uso = " · ".join(x for x in (("gráfica %d %%" % g) if g is not None and g >= 1 else (("gráfica del Mac %d %%" % gpu_maquina) if gpu_maquina else ""),
                                          "CPU %d %%" % c) if x)
            fichas["voces"] = {"id": "voces-entreno-mac", "kind": "agent", "name": "Entreno de voces · Mac", "brand": "rvc", "engine": "Applio · RVC",
                               "state": "run", "action": "voice", "project": "Escuela de dibujo", "task": ("Entrena una voz (RVC) · " + uso)[:160], "ttl": 60}
            continue
        agente, marca, que, archivo = describir(pid, P)
        if re.search(r"ollama", P[pid]["cmd"], re.I) and not agente:   # el servidor de modelos: qué modelos tiene cargados
            agente, marca, que = "Ollama", "", "modelo local"
            try: archivo = ", ".join(x["name"] for x in json.loads(urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=2).read()).get("models", []))
            except Exception: archivo = ""
        clave = agente or "Mac"
        if clave in fichas: continue
        g = G.get(pid); c = P[pid]["cpu"]
        uso = " · ".join(x for x in (("gráfica %d %%" % g) if g is not None and g >= 1 else (("gráfica del Mac %d %%" % gpu_maquina) if gpu_maquina else ""),
                                      "CPU %d %%" % c) if x)
        tarea = que + ((" «%s»" % archivo) if archivo else "") + " · " + uso
        if agente == "Hermes":
            ses = hermes_sesion()
            if ses: tarea += " · sesión «%s»" % ses
        fichas[clave] = {"id": "mac-trabajo-%s" % re.sub(r"\W+", "-", clave.lower()), "kind": "agent",
                         "name": ("%s · Mac" % agente) if agente else "Mac · proceso sin agente", "brand": marca or "",
                         "state": "run", "action": "system", "project": proyecto_de(P[pid]["cmd"] + " " + tarea), "task": tarea[:160], "ttl": 60}
    for clave, mira in (("Claude Code", claude_mac), ("Hermes", hermes_mac)):   # lo que dice su registro manda sobre lo que se deduce de la CPU
        try: f = mira()
        except Exception as e: print(clave + ":", e, flush=True); f = None
        if f: fichas[clave] = f
    return list(fichas.values())

_MAC = {"activas": {}, "t": 0}
def informar_mac(gpu_maquina):
    fichas = {f["id"]: f for f in trabajo_mac(gpu_maquina)}
    for fid, f in fichas.items():
        prev = _MAC["activas"].get(fid)
        if not prev or prev["task"] != f["task"] or time.time() - _MAC["t"] > 30: enviar(f)
    for fid, prev in list(_MAC["activas"].items()):
        if fid not in fichas: enviar({**prev, "state": "ok", "task": "terminó · " + prev["task"][:100], "ttl": 120}); _MAC["activas"].pop(fid)
    _MAC["activas"].update(fichas)
    if fichas: _MAC["t"] = time.time()

def bucle():
    ultimo, t_codex, t_upd, t_mac = None, 0, time.time(), 0
    while True:
        m = None
        try: m = maquina(); enviar_maquina(m)          # cada 3 s: lo más en vivo posible sin cargar el Mac
        except Exception as e: print("máquina:", e, flush=True)
        if time.time() - t_mac > 10:                    # cada 10 s: quién trabaja y en qué
            t_mac = time.time()
            try: informar_mac((m or {}).get("gpu"))
            except Exception as e: print("trabajo del Mac:", e, flush=True)
        if time.time() - t_codex > 20:
            t_codex = time.time()
            try:
                r = estado()
                if r and (r != ultimo or int(time.time()) % 60 < 20): enviar(r); ultimo = r
            except Exception as e:
                print("vigía:", e, flush=True)
        if time.time() - t_upd > 3600: t_upd = time.time(); autoactualizar()
        time.sleep(3)

def instalar():
    os.makedirs(DEST, exist_ok=True); shutil.copy(__file__, os.path.join(DEST, "vigia.py"))
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    with open(PLIST, "w") as f:
        f.write(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.faro.vigia</string>
<key>ProgramArguments</key><array><string>{sys.executable}</string><string>{os.path.join(DEST, "vigia.py")}</string></array>
<key>EnvironmentVariables</key><dict><key>FARO_URL</key><string>{FARO}</string></dict>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
<key>StandardErrorPath</key><string>{os.path.join(DEST, "vigia.log")}</string>
</dict></plist>""")
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True)
    subprocess.run(["launchctl", "load", PLIST], check=True)
    print("Vigía instalado. Avisará a Faro (%s) de lo que haga Codex en este Mac y de su CPU y gráfica." % FARO)

if __name__ == "__main__":
    if "--instalar" in sys.argv: instalar()
    elif "--quitar" in sys.argv:
        subprocess.run(["launchctl", "unload", PLIST]); os.path.exists(PLIST) and os.remove(PLIST); print("Vigía quitado.")
    else: bucle()
