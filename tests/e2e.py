#!/usr/bin/env python3
"""
End-to-end test of mortups (Mercury layout): SMP + mirror + CMP with real
Minecraft 1.12.2 servers, real players (offline protocol bots) and a fake
Discord library with the 4 Mercury channels.

Usage:  python tests/e2e.py <server.jar> <java8> [PCRC.pyz]
Needs:  7-Zip in PATH; for PCRC also its libraries in this Python.
Runs in a temp folder and never touches anything else.  ~6 minutes.
"""
import asyncio, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, time, types, zlib
from pathlib import Path

JAR, JAVA = Path(sys.argv[1]).resolve(), sys.argv[2]
PYZ = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
REPO = Path(__file__).resolve().parent.parent
CH_CHAT, CH_SMP, CH_MIRROR, CH_CMP = 100, 1, 2, 3
results = []

def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  — {detail}" if detail and not ok else ""), flush=True)

def wait(cond, timeout, step=0.5):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if cond(): return True
        except Exception: pass
        time.sleep(step)
    return False

# ── minimal 1.12.2 client (protocol 340, offline) ────────────────────────────
def _vi(n):
    o = b""
    while True:
        b = n & 0x7F; n >>= 7
        if n: o += bytes([b | 0x80])
        else: return o + bytes([b])
def _rvb(d, i):
    n = sh = 0
    while True:
        b = d[i]; i += 1; n |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80: return n, i
def _st(x): x = x.encode(); return _vi(len(x)) + x

def _flat(c):
    """Chat component -> plain text (vanilla splits `say` messages word by word)."""
    if isinstance(c, str): return c
    if isinstance(c, list): return "".join(_flat(x) for x in c)
    return c.get("text", "") + "".join(_flat(x) for x in c.get("with", []) + c.get("extra", []))

class Bot:
    def __init__(self, port, name):
        self.port, self.name, self.seen, self.comp, self.alive, self.kick = port, name, [], -1, False, None
        self.s = socket.create_connection(("127.0.0.1", port), timeout=10)
        self._send(0, _vi(340) + _st("127.0.0.1") + struct.pack(">H", port) + _vi(2))
        self._send(0, _st(name))
        while True:
            pid, d = self._recv()
            if pid == 3: self.comp, _ = _rvb(d, 0)
            elif pid == 0: self.kick = d.decode(errors="replace"); return
            elif pid == 2: break
        self.alive = True
        threading.Thread(target=self._loop, daemon=True).start()
    def _send(self, pid, data):
        p = _vi(pid) + data
        if self.comp >= 0: p = _vi(0) + p
        self.s.sendall(_vi(len(p)) + p)
    def _rvi(self):
        n = sh = 0
        while True:
            c = self.s.recv(1)
            if not c: raise ConnectionError
            n |= (c[0] & 0x7F) << sh; sh += 7
            if not c[0] & 0x80: return n
    def _recv(self):
        n = self._rvi(); d = b""
        while len(d) < n:
            c = self.s.recv(n - len(d))
            if not c: raise ConnectionError
            d += c
        if self.comp >= 0:
            ul, i = _rvb(d, 0); d = d[i:] if ul == 0 else zlib.decompress(d[i:])
        pid, i = _rvb(d, 0); return pid, d[i:]
    def _loop(self):
        self.s.settimeout(None)
        try:
            while True:
                pid, d = self._recv()
                if pid == 0x1F: self._send(0x0B, d[:8])
                elif pid == 0x0F:
                    ln, i = _rvb(d, 0); self.seen.append(_flat(json.loads(d[i:i + ln])))
                elif pid == 0x1A: break
        except Exception: pass
        self.alive = False
    def say(self, text): self._send(0x02, _st(text))
    def saw(self, text): return any(text in x for x in self.seen)
    def close(self):
        try: self.s.close()
        except Exception: pass

def ping(port):
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall((lambda b: _vi(len(b)) + b)(_vi(0) + _vi(340) + _st("x") + struct.pack(">H", port) + _vi(1)))
    s.sendall(_vi(1) + _vi(0)); s.settimeout(5); d = s.recv(4096); s.close(); return d.decode(errors="replace")

# ── fake discord.py ──────────────────────────────────────────────────────────
sent = []   # (channel id, text)
class _Ch:
    def __init__(s, i): s.id = i
    async def send(s, m, **k): sent.append((s.id, m))
class _Client:
    inst = None
    def __init__(s, **k): s.ev = {}; s.user = "MercuryBot"; s.loop = None; _Client.inst = s
    def event(s, f): s.ev[f.__name__] = f; return f
    def get_channel(s, i): return _Ch(i) if i else None
    def run(s, *a, **k):
        s.loop = asyncio.new_event_loop(); asyncio.set_event_loop(s.loop)
        s.loop.run_until_complete(s.ev["on_ready"]()); s.loop.run_forever()
fake = types.ModuleType("discord")
fake.Client = _Client
fake.Intents = types.SimpleNamespace(default=lambda: types.SimpleNamespace(message_content=False))
fake.AllowedMentions = types.SimpleNamespace(none=lambda: None)
sys.modules["discord"] = fake

def dc(channel, text, wait_reply=4):
    n = len(sent)
    msg = types.SimpleNamespace(author=types.SimpleNamespace(bot=False, display_name="Tester"), channel=_Ch(channel), content=text)
    asyncio.run_coroutine_threadsafe(_Client.inst.ev["on_message"](msg), _Client.inst.loop).result(120)
    time.sleep(wait_reply)
    return [m for c, m in sent[n:] if c == channel]
def in_channel(channel, text, since=0): return any(text in m for c, m in sent[since:] if c == channel)

# ── world under test ─────────────────────────────────────────────────────────
root = Path(tempfile.mkdtemp(prefix="mortups-e2e-"))
print("test folder:", root, flush=True)
shutil.copy(REPO / "mortups.py", root)
shutil.copy(JAR, root / "server.jar")
for d in ("mmp", "cmp"):
    (root / d).mkdir(); shutil.copy(JAR, root / d / "server.jar")
if PYZ: (root / "pcrc").mkdir(); shutil.copy(PYZ, root / "pcrc" / "PCRC.pyz")
(root / "eula.txt").write_text("eula=true\n")
(root / "server.properties").write_text("server-port=25565\nenable-rcon=true\nrcon.port=25575\nrcon.password=smp-pw\n"
                                        "online-mode=false\nlevel-name=Mercury\nview-distance=4\n")
(root / "mortups.jsonc").write_text(json.dumps({
  "server": {"java_exe": JAVA, "max_ram_gb": 1, "min_ram_gb": 1, "startup_wait_sec": 10, "public_address": "test:25565"},
  "rcon": {"port": 25575, "password": "smp-pw"},
  "backups": {"on_start": True, "restore_countdown_sec": 2},
  "permissions": {k: {"enabled": True, "level": "everyone"} for k in ("help", "backup", "backups", "restore", "server", "mirror", "replay")},
  "crash_restart": {"enabled": True, "cooldown_sec": 3},
  "hibernate": {"enabled": True, "idle_min": 0},
  "discord": {"enabled": True, "bot_token": "x", "channel_id": str(CH_SMP), "chat_channel_id": str(CH_CHAT),
              "mirror_channel_id": str(CH_MIRROR), "cmp_channel_id": str(CH_CMP), "standby_when_stopped": True},
  "mirror": {"enabled": True, "server_dir": "mmp", "server_ram_gb": 1, "server_port": 25563, "server_java_exe": JAVA,
             "rcon": {"port": 25573, "password": "mirror-pw"}, "auto_start": True, "world_sync_enabled": True},
  "cmp": {"enabled": True, "server_dir": "cmp", "server_ram_gb": 1, "server_port": 25562, "server_java_exe": JAVA,
          "rcon": {"port": 25572, "password": "cmp-pw"}, "auto_start": False},
  "pcrc": {"enabled": bool(PYZ), "auto_restart": False},
}))
os.chdir(root); sys.path.insert(0, str(root))
import mortups as m
m._ask = lambda *a, **k: True   # answer "yes" to the first-run setup questions
threading.Thread(target=m.main, daemon=True, name="mortups").start()

smp_up = lambda: bool(m.invoke_rcon("list"))
try:
    # 1. startup
    check("SMP arranca y responde RCON", wait(smp_up, 90))
    check("Mirror (mmp/) se crea y arranca solo", wait(lambda: bool(m.side_rcon("mirror", "list")), 90))
    # (the copy of the SMP world is checked later with !sync: on a brand-new SMP there is no world yet)
    check("CMP creado como superflat, sin arrancar", "level-type=FLAT" in (root / "cmp" / "server.properties").read_text()
          and not m.side_running("cmp"))
    check("Bot de Discord avisa online en #smp", wait(lambda: in_channel(CH_SMP, "online"), 20))
    check("Backup de arranque (en segundo plano)", wait(lambda: any(root.glob("backups/backup_startup_*.7z")), 120))
    for d in ("mmp", "cmp"):
        p = root / d / "server.properties"; p.write_text(p.read_text() + "online-mode=false\n")
    m.side_stop("mirror"); m.side_start("mirror")
    wait(lambda: bool(m.side_rcon("mirror", "list")), 90); time.sleep(16)

    # 2. chat bridge
    ana = Bot(25565, "Ana"); beto = Bot(25563, "Beto"); time.sleep(4)
    ana.say("hola desde smp")
    check("Chat SMP -> canal de chat Discord", wait(lambda: in_channel(CH_CHAT, "hola desde smp"), 10))
    check("Chat SMP -> jugador en el mirror", wait(lambda: beto.saw("hola desde smp"), 10))
    beto.say("hola desde mirror")
    check("Chat mirror -> jugador en el SMP", wait(lambda: ana.saw("hola desde mirror"), 15))
    check("Entradas avisadas en Discord", in_channel(CH_CHAT, "Ana") and in_channel(CH_CHAT, "joined"))
    dc(CH_CHAT, "hola desde discord", 3)
    check("Canal de chat Discord -> juego", wait(lambda: ana.saw("hola desde discord") and beto.saw("hola desde discord"), 10))
    dc(CH_CHAT, "!stop", 2)
    check("!stop en el canal de chat NO apaga nada", smp_up())

    # 3. in-game commands
    ana.say("!help")
    check("!help en el juego", wait(lambda: ana.saw("Available commands"), 15))
    ana.say("!servers")
    time.sleep(12)
    check("!servers no dispara !server", not ana.saw("Main server"))
    ana.say("!server")
    check("!server muestra la dirección", wait(lambda: ana.saw("test:25565"), 15))
    ana.say("!backup e2e")
    check("!backup crea un backup con nombre", wait(lambda: any(root.glob("backups/backup_manual_e2e_*.7z")), 90))
    ana.say("!backups")
    check("!backups lista los backups", wait(lambda: ana.saw("backup_manual_e2e"), 15))

    # 4. Discord commands
    r = dc(CH_SMP, "!backup desde discord", 1)
    check("!backup desde Discord", wait(lambda: in_channel(CH_SMP, "Backup done"), 120)
          and any(root.glob("backups/backup_manual_desde discord_*.7z")), r)
    r = dc(CH_SMP, "!backups")
    check("!backups desde Discord lista", any("backup_manual_e2e" in x for x in r), r)
    r = dc(CH_SMP, "!status")
    check("!status en #smp", any("Online" in x for x in r), r)
    dc(CH_SMP, "!say aviso desde discord")
    check("!say llega al juego", wait(lambda: ana.saw("aviso desde discord"), 10))
    check("!help de Discord responde", any("Command Reference" in x for x in dc(CH_SMP, "!help")))
    r = dc(CH_CMP, "!start", 2)
    check("!start en #cmp arranca el CMP", any("started" in x for x in r) and wait(lambda: bool(m.side_rcon("cmp", "list")), 90), r)
    time.sleep(16)
    caro = Bot(25562, "Caro"); time.sleep(3); caro.say("hola desde cmp")
    check("Chat CMP -> canal de chat y SMP", wait(lambda: in_channel(CH_CHAT, "hola desde cmp") and ana.saw("hola desde cmp"), 15))
    check("!status en #cmp", any("online" in x for x in dc(CH_CMP, "!status")))
    r = dc(CH_MIRROR, "!sync", 1)
    check("!sync pide confirmación", any("confirm" in x for x in r), r)
    beto.close(); time.sleep(2)
    r = dc(CH_MIRROR, "!sync confirm", 1)
    check("!sync confirm copia Mercury -> Mercury", wait(lambda: in_channel(CH_MIRROR, "Copied: Mercury -> Mercury"), 90), sent[-3:])
    check("SMP sigue vivo tras el sync", smp_up())
    check("Mirror vuelve a arrancar tras el sync", wait(lambda: bool(m.side_rcon("mirror", "list")), 90))
    caro.close(); dc(CH_CMP, "!stop", 1)
    check("!stop en #cmp apaga el CMP", wait(lambda: not m.side_running("cmp"), 40))

    # 5. PCRC
    if PYZ:
        r = dc(CH_SMP, "!replay start", 1)
        check("!replay start", wait(lambda: m._pcrc.is_alive(), 30), r)
        time.sleep(30)
        dc(CH_SMP, "!replay stop", 1)
        check("!replay stop guarda el .mcpr", wait(lambda: any(root.glob("pcrc/PCRC_recordings/*.mcpr")), 90))

    # 6. restore (in game)
    wait(lambda: not m._backup_lock.locked(), 120)
    name = next(root.glob("backups/backup_manual_e2e_*.7z")).name
    t0 = len(sent); ana.say(f"!restore {name}")
    check("!restore reinicia el SMP", wait(lambda: in_channel(CH_SMP, "Restore complete", t0), 120)
          and wait(smp_up, 120))
    ana.close()
    wait(lambda: not m._backup_lock.locked(), 120); time.sleep(10)
    r = dc(CH_SMP, f"!restore {name}", 1)
    check("!restore desde Discord pide confirmación", any("confirm" in x for x in r), r)
    t0 = len(sent); dc(CH_SMP, f"!restore {name} confirm", 1)
    check("!restore confirm desde Discord restaura y reinicia",
          wait(lambda: in_channel(CH_SMP, "Restore complete", t0), 120) and wait(smp_up, 120))
    time.sleep(10)

    # 7. crash restart
    t0 = len(sent); old = m._st.proc.pid
    m._st.proc.kill()
    check("Crash: avisa y reinicia solo", wait(lambda: in_channel(CH_SMP, "Crashed", t0), 30)
          and wait(lambda: m._st.proc.pid != old and smp_up(), 120))
    time.sleep(5)

    # 8. hibernation (nobody online, idle_min 0 -> sleeps at the next 60 s check)
    check("Hiberna con el server vacío", wait(lambda: m._st.hibernating and not smp_up(), 150))
    check("Lista de servers lo muestra dormido", wait(lambda: "Sleeping" in ping(25565), 30))
    try: Bot(25565, "Despertador")
    except Exception: pass
    check("Entrar lo despierta", wait(smp_up, 120))

    # 9. stop + standby + start + final stop
    time.sleep(5); t0 = len(sent)
    dc(CH_SMP, "!stop", 1)
    check("!stop hace backup y apaga", wait(lambda: in_channel(CH_SMP, "Backup done", t0), 120) and wait(lambda: not smp_up(), 60))
    check("Queda en espera de !start", wait(lambda: in_channel(CH_SMP, "!start", t0), 20))
    dc(CH_SMP, "!start", 1)
    check("!start lo vuelve a prender", wait(smp_up, 120))
    m._cfg["discord"]["standby_when_stopped"] = False
    time.sleep(5); dc(CH_SMP, "!stop", 1)
    check("Apagado final: mortups termina y apaga el mirror",
          wait(lambda: not [t for t in threading.enumerate() if t.name == "mortups"], 180) and not m.side_running("mirror"))
    crashes = list(root.glob("**/crash-reports/*.txt"))
    check("Ningún crash de Minecraft en todo el test", not crashes, [str(c) for c in crashes])
finally:
    for key in ("mirror", "cmp"):
        try: m.side_stop(key)
        except Exception: pass
    try: m._st.proc and m._st.proc.kill()
    except Exception: pass
    ok = sum(r for _, r in results)
    print(f"\n{ok}/{len(results)} OK" + ("" if ok == len(results) else "  — FALLOS: " + ", ".join(n for n, r in results if not r)), flush=True)
    os._exit(0 if ok == len(results) else 1)
