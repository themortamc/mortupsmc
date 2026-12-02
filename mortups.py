#!/usr/bin/env python3
# =============================================================================
#   mortups.py  —  v3.6
#   Minecraft Server Manager  ·  Windows / Linux / macOS  ·  by mortamc
#
#   CONFIGURATION:  Edit mortups.jsonc  (auto-created on first run).
#   All settings are documented inline with // comments.
#
#   HOW TO RUN:
#     Windows : python mortups.py
#     Linux   : python3 mortups.py
#     macOS   : python3 mortups.py
#
#   Dependencies that require installation are handled automatically.
# =============================================================================

import os, sys, re, json, shutil, socket, struct, subprocess
import time, signal, platform, threading, hashlib, secrets, gzip, operator
import ast as _ast_mod
import queue as _queue_mod
from pathlib import Path
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

_PLAT       = platform.system()          # "Windows" | "Linux" | "Darwin"
IS_WINDOWS  = _PLAT == "Windows"
IS_MACOS    = _PLAT == "Darwin"
IS_LINUX    = _PLAT == "Linux"
_SCRIPT_DIR = Path(__file__).parent.resolve()
_VERSION    = "3.6"


# ─────────────────────────────────────────────────────────────────────────────
#  JSONC PARSER
# ─────────────────────────────────────────────────────────────────────────────

def _parse_jsonc(text: str) -> dict:
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if c == '\\' and in_str:
            out.append(c); out.append(text[i+1] if i+1<n else ''); i+=2; continue
        if c == '"':
            in_str = not in_str; out.append(c); i+=1; continue
        if in_str:
            out.append(c); i+=1; continue
        if c == '/' and i+1<n and text[i+1] == '*':
            e = text.find('*/', i+2)
            if e==-1: break
            out.append('\n'*text[i:e+2].count('\n')); i=e+2; continue
        if c == '/' and i+1<n and text[i+1] == '/':
            e = text.find('\n', i)
            if e==-1: break
            i=e; continue
        if c == ',':
            j=i+1
            while j<n and text[j] in ' \t\r\n': j+=1
            if j<n and text[j] in '}]':
                i=j; continue
        out.append(c); i+=1
    return json.loads(''.join(out))


# ─────────────────────────────────────────────────────────────────────────────
#  DEFAULT JSONC CONFIG  (config + documentation in one file)
# ─────────────────────────────────────────────────────────────────────────────

_DEFAULT_JSONC = r"""{
  // ===========================================================================
  //  mortups v3.6  ·  Minecraft Server Manager  ·  Windows / Linux / macOS
  //  by mortamc
  //
  //  This file is your configuration AND your documentation.
  //  Format: JSONC (JSON with // comments). Works in VS Code, Notepad++, Sublime.
  //
  //  HOW TO RUN:
  //    Windows : python mortups.py
  //    Linux   : python3 mortups.py
  //    macOS   : python3 mortups.py
  //
  //  DEPENDENCIES (auto-installed on first run when features are enabled):
  //    Python 3.8+   Windows/macOS: https://python.org  (check "Add to PATH")
  //                  Linux        : pre-installed  (python3 --version)
  //    Java 8+       Windows: https://adoptium.net
  //                  Linux  : sudo apt install openjdk-8-jdk
  //                  macOS  : brew install openjdk@8
  //    7-Zip         Windows: https://7-zip.org  (or auto-detected)
  //                  Linux  : auto-installed (p7zip-full)
  //                  macOS  : brew install p7zip
  //    discord.py    auto-installed via pip when Discord is enabled
  //    PCRC.pyz      auto-downloaded when PCRC is enabled
  //    BungeeCord    auto-downloaded when bungee is enabled
  //
  //  IN-GAME COMMANDS  (type !help for the full list):
  //    !help                Show available commands
  //    !save                Force-save the world
  //    !backup [name]       Create a backup
  //    !backups             List backups in chat
  //    !restore <file>      Restore from backup and restart
  //    !server              Transfer to main server  (BungeeCord)
  //    !mirror              Transfer to mirror server (BungeeCord)
  //    !calc <expr>         In-game calculator
  //    !seed                Show world seed (private, only visible to you)
  //    !replay start/stop/status   Control PCRC recorder
  //    /trigger register set <PIN>   Create account (only you see it)
  //    /trigger login set <PIN>      Log in         (only you see it)
  //
  //  DISCORD COMMANDS  (!help in Discord for the full list):
  //    !help  !status  !say  !start  !stop  !restart  !test
  //    !replay start/stop/status
  //    !mirror status/sync/start/stop
  //    !bot list/spawn/kill/action
  //    !bungee start/stop/status
  // ===========================================================================


  // ── SERVER ──────────────────────────────────────────────────────────────────
  "server": {
    // Folder containing the server .jar.  Leave blank = same folder as mortups.py.
    // Windows: "C:\\Users\\you\\minecraft-server"
    // Linux  : "/home/you/minecraft-server"
    // macOS  : "/Users/you/minecraft-server"
    "dir": "",

    // Name of the .jar to launch.  Forge example: "forge-1.12.2-...-universal.jar"
    // If it does not exist, mortups offers to download vanilla 1.12.2 from Mojang.
    "jar": "server.jar",

    // Carpet Mod 1.12.2 (gnembon/carpetmod112).  true = mortups builds a SEPARATE
    // "<jar>-carpet.jar" from vanilla + Carpet and launches that one.
    // Your original jar and world are never modified.
    "carpet": false,

    // "java" if Java is in PATH, otherwise the full path.
    // Windows: "C:\\Program Files\\Eclipse Adoptium\\...\\bin\\java.exe"
    // Linux  : "/usr/lib/jvm/java-8-openjdk-amd64/bin/java"
    // macOS  : "/usr/local/opt/openjdk@8/bin/java"
    "java_exe": "java",

    "max_ram_gb": 4,
    "min_ram_gb": 4,   // Equal to max = no mid-game expansion (recommended)

    // Seconds to wait after Java launches before monitoring begins.
    // Vanilla 1.12.2 typically needs 15-30 s; modded can need 60-120 s.
    "startup_wait_sec": 40,

    // Public address shown via !server command (your IP or domain).
    "public_address": "your-ip:25565"
  },


  // ── BACKUPS ─────────────────────────────────────────────────────────────────
  "backups": {
    "enabled": true,

    // Blank = SERVER_DIR/backups
    "dir": "",

    "interval_min": 30,
    "retention_days": 3,
    "on_start": false,           // Create backup on every server start
    "compression_level": 5,      // 1 = fastest / 9 = smallest
    "compression_threads": 2,
    "max_shown_in_chat": 6,      // Max backups shown when typing !backups
    "restore_countdown_sec": 15, // Countdown before a restore starts

    "exclusions": [
      "-xr!backups", "-xr!logs", "-xr!crash-reports", "-xr!*.lck"
    ],
    "save_all_wait_sec": 5       // Wait after save-all before 7-Zip reads files
  },


  // ── RCON ────────────────────────────────────────────────────────────────────
  // Enable in server.properties:
  //   enable-rcon=true  |  rcon.port=25575  |  rcon.password=yourpassword
  "rcon": {
    "host": "127.0.0.1",
    "port": 25575,
    "password": "yourpassword"
  },


  // ── PERMISSIONS ─────────────────────────────────────────────────────────────
  //
  // Each in-game command has its own on/off switch and access level.
  //   "level": "everyone"  — any connected player
  //   "level": "ops"       — only players in ops.json
  //   "level": "whitelist" — only players listed in whitelist_players
  //
  "permissions": {
    "whitelist_players": ["mortamc"],  // Used when level = "whitelist"

    "save":    { "enabled": true,  "level": "everyone" },
    "backup":  { "enabled": true,  "level": "everyone" },
    "backups": { "enabled": true,  "level": "everyone" },
    "restore": { "enabled": true,  "level": "ops"      },
    "help":    { "enabled": true,  "level": "everyone" },
    "server":  { "enabled": true,  "level": "everyone" },
    "mirror":  { "enabled": true,  "level": "everyone" },
    "calc":    { "enabled": true,  "level": "everyone" },
    "seed":    { "enabled": true,  "level": "everyone" },
    "replay":  { "enabled": true,  "level": "ops"      }
  },


  // ── LOGIN SYSTEM ────────────────────────────────────────────────────────────
  //
  // Players are frozen in place (spectator + blindness) at their last
  // disconnection position until they authenticate.
  // No teleport happens — Minecraft already restores the player to their
  // last position on reconnect.  mortups simply freezes them THERE.
  //
  // Authentication uses the vanilla /trigger command (no OP needed, nobody
  // else sees it).  The password is a NUMERIC PIN (1-9 digits, not 0):
  //   /trigger register set 4821     then next time    /trigger login set 4821
  //
  // IMPORTANT — add this to server.properties to prevent the survival window
  // before mortups reacts (mortups also does this automatically):
  //   gamemode=3
  //
  // mortups will attempt to set gamemode=3 in server.properties automatically
  // when login is enabled.  You must RESTART the server after this change.
  //
  // Accounts are stored in mortups_accounts.json (SHA-256 + salt, never plaintext).
  //
  "login": {
    "enabled": false,
    "blindness": true,       // Prevent players from seeing surroundings
    "max_attempts": 5,       // Kick after this many wrong passwords (0 = unlimited)
    "kick_message": "Too many failed login attempts."
  },


  // ── CRASH RESTART ───────────────────────────────────────────────────────────
  //
  // Restarts automatically when the server crashes (exits unexpectedly).
  // Detection: mortups reads the log in real time.  If "Stopping the server"
  // appears in the log, it is a NORMAL stop.  Any other exit is a crash.
  //
  "crash_restart": {
    "enabled": false,
    "max_retries": 3,          // 0 = unlimited retries
    "cooldown_sec": 10,
    "stable_after_min": 5      // Reset crash counter after this many stable minutes
  },


  // ── HIBERNATE ───────────────────────────────────────────────────────────────
  //
  // Stops the main server when nobody is online for idle_min minutes, to
  // save RAM/CPU.  While asleep, mortups answers on the server port: the
  // server list shows it as sleeping, and the first player who tries to
  // join wakes it up (they reconnect ~30 s later).  Discord !start too.
  //
  "hibernate": {
    "enabled": false,
    "idle_min": 10,
    "motd": "Sleeping - join to wake me up",
    "wake_message": "Waking up the server... reconnect in 30 seconds."
  },

  // ── DISCORD ─────────────────────────────────────────────────────────────────
  //
  // SETUP:
  //   1. https://discord.com/developers/applications -> New Application -> Bot
  //   2. Bot -> Privileged Gateway Intents -> enable "Message Content Intent"
  //   3. OAuth2 -> URL Generator -> Scopes: bot -> Permissions: Read+Send Messages
  //   4. Set enabled to true; discord.py is installed automatically
  //   5. Paste Bot Token into bot_token, right-click channel -> Copy ID into channel_id
  //
  "discord": {
    "enabled": false,
    "bot_token": "",
    "channel_id": 0,
    "chat_channel_id": 0,            // Shared chat of all servers (0 = per-server channels)
    "mirror_channel_id": 0,          // Mirror commands channel (0 = none)
    "cmp_channel_id": 0,             // CMP commands channel    (0 = none)
    "command_prefix": "!",
    "stop_with_backup": true,
    "standby_when_stopped": true
  },


  // ── BUNGEECORD (proxy for seamless server switching) ─────────────────────────
  //
  // BungeeCord is a proxy that sits in front of your servers.
  // It enables !server and !mirror to TRANSFER players seamlessly instead
  // of just kicking them with an address to copy-paste.
  //
  // HOW IT WORKS:
  //   Players connect to BungeeCord (proxy_port) instead of directly to the server.
  //   BungeeCord routes them to the configured backend servers.
  //   When a player types !mirror, mortups tells BungeeCord to transfer them.
  //
  // IMPORTANT PORT CHANGES REQUIRED:
  //   Your main server must change from port 25565 to main_port (default 25566).
  //   Players connect to BungeeCord on proxy_port (25565) as before.
  //   Change server-port in server.properties to match main_port.
  //
  // BungeeCord.jar is downloaded automatically when enabled = true.
  //
  "bungeecord": {
    "enabled": false,
    "dir": "",                // Blank = bungee/ folder next to mortups.py
    "java_exe": "java",
    "proxy_port": 25565,      // Port players connect to (BungeeCord)
    "main_port": 25566,       // Port the main Minecraft server listens on
    "mirror_port": 25567,     // Port the mirror Minecraft server listens on
    "online_mode": true       // Match your server's online-mode setting
  },


  // ── CALCULATOR ──────────────────────────────────────────────────────────────
  //
  // In-game command: !calc <expression>
  // Example: !calc 2^10 * 1.5  ->  result shown only to the player who asked
  // Supported: + - * / ^ % ( )  and numbers
  //
  "calculator": {
    "enabled": true,
    "private": true   // true = result shown only to the requester via /tell
  },


  // ── SEED ────────────────────────────────────────────────────────────────────
  //
  // !seed shows the world seed via /tell (only the requesting player can see it).
  // Does not require OP — mortups queries it via RCON.
  //
  "seed": {
    "enabled": true
  },


  // ── PCRC (Replay Recorder) ───────────────────────────────────────────────────
  //
  // PCRC connects to your server as a Minecraft client and records .mcpr files
  // viewable with the ReplayMod.
  //
  // SETUP:
  //   1. Set enabled = true.  PCRC.pyz is downloaded automatically.
  //   2. Run mortups once — PCRC will generate a config.json in its work folder.
  //   3. Edit that config.json with your server address, port, and account.
  //      For offline (non-premium) servers: set online-mode=false there too.
  //   4. Use !replay start  (in-game or Discord) to begin recording.
  //
  // In-game:  !replay start  |  !replay stop  |  !replay status
  // Discord:  !replay start  |  !replay stop  |  !replay status
  //
  "pcrc": {
    "enabled": false,
    "pyz_path": "",               // Blank = auto-download to pcrc/ folder
    "work_dir": "",               // Blank = pcrc/ folder next to mortups.py
    "username": "PCRC_bot",       // Name it joins with on offline servers (whitelist it if needed)
    "extra_args": [],
    "auto_restart": false,
    "max_restarts": 3,
    "restart_cooldown_sec": 15
  },


  // ── MIRROR SERVER ────────────────────────────────────────────────────────────
  //
  // Forwards events from the main server to a secondary mirror server.
  // World sync copies world files from main to mirror (mirror briefly stopped).
  //
  // In-game:  !mirror  (shows address or transfers via BungeeCord)
  // Discord:  !mirror status / sync / start / stop
  //
  // Automatic setup:  set enabled = true.  On first run mortups asks before
  // creating mirror/ with its own jar (+ Carpet if server.carpet), eula.txt,
  // server.properties (port, RCON, creative if "creative") and a COPY of the
  // main world.  !mirror sync (Discord) refreshes the copy.
  // It never writes inside your main server folder, and never overwrites
  // files that already exist in the mirror folder.
  //
  "mirror": {
    "enabled": false,
    "rcon": {
      "host": "127.0.0.1",
      "port": 25576,
      "password": "mirrorpassword"
    },
    "server_dir": "mirror",    // Relative = next to mortups.py.  Blank if you manage the mirror yourself
    "server_jar": "server.jar",
    "server_java_exe": "java",
    "server_ram_gb": 2,
    "server_port": 25567,      // Must match bungeecord.mirror_port if you use BungeeCord
    "creative":   true,        // Auto-setup: gamemode=1 + force-gamemode
    "auto_start": true,        // Start the mirror together with the main server
    "public_address": "your-mirror-ip:25567",
    "sync_admin":  false,
    "world_sync_enabled": false,
    "world_sync_interval_min": 0,  // 0 = manual only via !mirror sync
    "prefix": "[Main]"
  },


  // ── CMP (creative test server) ──────────────────────────────────────────────
  //
  // Empty SUPERFLAT creative world for testing.  Same automatic setup as the
  // mirror (asks first, own folder, never touches the SMP) but no world copy.
  // Discord:  !cmp status / start / stop
  //
  "cmp": {
    "enabled": false,
    "rcon": {
      "host": "127.0.0.1",
      "port": 25577,
      "password": "cmppassword"
    },
    "server_dir": "cmp",       // Relative = next to mortups.py
    "server_jar": "server.jar",
    "server_java_exe": "java",
    "server_ram_gb": 2,
    "server_port": 25568,
    "creative":   true,
    "auto_start": true,
    "public_address": "your-ip:25568"
  },


  // ── CHAT BRIDGE ─────────────────────────────────────────────────────────────
  //
  // SMP, mirror and CMP share their chat in game ("[SMP] <player> hi").
  // Discord channels (right-click the channel -> Copy ID):
  //   discord.chat_channel_id    ONE chat for all servers ("[CMP] Ana: hi");
  //                              what you write there reaches every server.
  //                              0 = each server chats in its own channel below.
  //   discord.channel_id         SMP commands  (!status !stop !backup ...)
  //   discord.mirror_channel_id  mirror commands (!status !start !stop !say !sync)
  //   discord.cmp_channel_id     CMP commands    (!status !start !stop !say)
  //
  "bridge": {
    "enabled": true,
    "ingame": true,          // Share chat between SMP / mirror / CMP
    "joins_leaves": true     // Also announce joins and leaves
  },


  // ── BOT CONTROL (Carpet Mod fake players) ──────────────────────────────────
  //
  // Requires gnembon Carpet Mod: https://github.com/gnembon/carpetmod/releases
  // Discord: !bot list / spawn <n> / kill <n> / action <n> <a>
  //
  "bot_control": {
    "enabled": false,
    "allowed_actions": [
      "use", "attack", "jump", "drop all", "drop mainhand", "sprint", "sneak"
    ]
  },


  // ── AUTO-INSTALL ────────────────────────────────────────────────────────────
  "auto_install": {
    "discord_py":    true,   // pip install discord.py  (when Discord is enabled)
    "7zip_linux":    false,  // sudo apt install p7zip-full  (needs sudo)
    "7zip_macos":    false,  // brew install p7zip  (needs Homebrew)
    "pcrc_download": true,   // Download PCRC.pyz from GitHub automatically
    "bungee_download": true  // Download BungeeCord.jar automatically
  },


  // ── EXTRA 7-ZIP PATHS ───────────────────────────────────────────────────────
  "seven_zip_extra_paths": []
}
"""


# ─────────────────────────────────────────────────────────────────────────────
#  CONFIG LOAD
# ─────────────────────────────────────────────────────────────────────────────

def _deep_merge(base: dict, over: dict) -> dict:
    out = base.copy()
    for k, v in over.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


_DEFAULT_CFG: Dict[str, Any] = _parse_jsonc(_DEFAULT_JSONC)

_CFG_JSONC     = _SCRIPT_DIR / "mortups.jsonc"
_CFG_JSON      = _SCRIPT_DIR / "mortups.json"
_ACCOUNTS_FILE = _SCRIPT_DIR / "mortups_accounts.json"

_paused = False
def _pause() -> None:
    """Keep the window open (double-click on Windows) — runs at most once."""
    global _paused
    if _paused or not sys.stdin or not sys.stdin.isatty(): return
    _paused = True
    try: input("\n  Press Enter to exit...")
    except (EOFError, KeyboardInterrupt): pass


def _ask(question: str, default: bool = False) -> bool:
    """Yes/no prompt.  Without a console (service, pipe) returns the default."""
    if not sys.stdin or not sys.stdin.isatty(): return default
    hint = "[Y/n]" if default else "[y/N]"
    try: ans = input(f"\n  >>> {question} {hint}: ").strip().lower()
    except (EOFError, KeyboardInterrupt): return default
    return default if not ans else ans in ("y", "yes", "s", "si", "sí")


if not _CFG_JSONC.is_file() and not _CFG_JSON.is_file():
    _CFG_JSONC.write_text(_DEFAULT_JSONC, encoding="utf-8")
    print(f"\n  [mortups] Created config: {_CFG_JSONC}")
    print("  [mortups] Open it, fill in your settings (RCON password at least) and run mortups again.\n")
    _pause(); sys.exit(0)

_active_cfg = _CFG_JSONC if _CFG_JSONC.is_file() else _CFG_JSON

try:
    _raw    = _active_cfg.read_text(encoding="utf-8")
    _loaded = _parse_jsonc(_raw) if _active_cfg.suffix == ".jsonc" else json.loads(_raw)
    _cfg: Dict[str, Any] = _deep_merge(_DEFAULT_CFG, _loaded)
except Exception as _e:
    print(f"\n  [mortups] Config error ({_active_cfg.name}): {_e}")
    print("  [mortups] Check for a missing comma or quote near that line.\n")
    _pause(); sys.exit(1)


# ─────────────────────────────────────────────────────────────────────────────
#  PATHS & CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────

_sc = _cfg["server"]

SERVER_DIR = Path(_sc["dir"]).resolve() if _sc["dir"] else _SCRIPT_DIR
BACKUP_DIR = (
    Path(_cfg["backups"]["dir"]).resolve() if _cfg["backups"]["dir"]
    else SERVER_DIR / "backups"
)
LOG_FILE  = SERVER_DIR / "logs" / "latest.log"
JAVA_ARGS = [
    f"-Xmx{_sc['max_ram_gb']}G", f"-Xms{_sc['min_ram_gb']}G",
    "-jar", _sc["jar"], "nogui",
]

S = "\u00a7"  # § — Minecraft color code prefix


# ─────────────────────────────────────────────────────────────────────────────
#  ANSI COLORS & write_log
# ─────────────────────────────────────────────────────────────────────────────

_C: Dict[str, str] = {
    "white": "", "green": "\033[32m", "red": "\033[31m", "cyan": "\033[36m",
    "yellow": "\033[33m", "darkgray": "\033[90m", "magenta": "\033[35m",
    "blue": "\033[34m", "reset": "\033[0m",
}

if IS_WINDOWS:
    try:
        import ctypes
        if not ctypes.windll.kernel32.SetConsoleMode(
                ctypes.windll.kernel32.GetStdHandle(-11), 7):
            raise OSError("no ANSI")
    except Exception:
        _C = {k: "" for k in _C}


def write_log(msg: str, color: str = "white", tag: str = "INFO") -> None:
    a = _C.get(color.lower(), "")
    r = _C["reset"] if a else ""
    print(f"{a}[{datetime.now():%H:%M:%S}][{tag}] {msg}{r}", flush=True)


# ─────────────────────────────────────────────────────────────────────────────
#  AUTO-INSTALL
# ─────────────────────────────────────────────────────────────────────────────

def _pip_install(package: str, import_name: Optional[str] = None) -> bool:
    """Install a Python package via pip. Returns True on success."""
    try:
        __import__(import_name or package)
        return True
    except ImportError:
        pass
    write_log(f"Installing {package} via pip...", "yellow", "INSTALL")
    r = subprocess.run(
        [sys.executable, "-m", "pip", "install", package, "--quiet"],
        capture_output=True,
    )
    if r.returncode == 0:
        write_log(f"{package} installed.", "green", "INSTALL")
        return True
    write_log(f"pip install {package} failed: {r.stderr.decode(errors='replace')[:200]}", "red", "INSTALL")
    return False


def _auto_install_discord() -> bool:
    if not _cfg["auto_install"].get("discord_py", True):
        return False
    return _pip_install("discord.py", "discord")


def _auto_install_7zip() -> Optional[str]:
    ai = _cfg["auto_install"]
    if IS_LINUX and ai.get("7zip_linux", False):
        write_log("Installing p7zip-full via apt...", "yellow", "INSTALL")
        r = subprocess.run(["sudo","apt-get","install","-y","p7zip-full"], capture_output=True)
        if r.returncode == 0:
            return shutil.which("7z") or shutil.which("7za")
    if IS_MACOS and ai.get("7zip_macos", False):
        write_log("Installing p7zip via brew...", "yellow", "INSTALL")
        r = subprocess.run(["brew","install","p7zip"], capture_output=True)
        if r.returncode == 0:
            return shutil.which("7z") or shutil.which("7za")
    return None


def _auto_download_file(url: str, dest: Path, label: str) -> bool:
    """Download a file from url to dest. Returns True on success."""
    if dest.is_file():
        return True
    write_log(f"Downloading {label}...", "yellow", "INSTALL")
    try:
        import urllib.request
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".dl")
        req = urllib.request.Request(url, headers={"User-Agent": "mortups"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dest)
        write_log(f"{label} downloaded to {dest}", "green", "INSTALL")
        return True
    except Exception as e:
        write_log(f"Download failed ({label}): {e}", "red", "INSTALL")
        return False


def _auto_download_pcrc() -> Optional[Path]:
    pc = _cfg["pcrc"]
    if not pc.get("enabled", False) or not _cfg["auto_install"].get("pcrc_download", True):
        return None
    wd    = Path(pc["work_dir"]) if pc.get("work_dir") else _SCRIPT_DIR / "pcrc"
    wd.mkdir(parents=True, exist_ok=True)
    dest  = wd / "PCRC.pyz"
    if dest.is_file():
        return dest
    try:
        import urllib.request
        api = "https://api.github.com/repos/Fallen-Breath/PCRC/releases/latest"
        with urllib.request.urlopen(
            urllib.request.Request(api, headers={"User-Agent": "mortups"}), timeout=15
        ) as resp:
            release = json.loads(resp.read())
        url = next(
            (a["browser_download_url"] for a in release.get("assets", [])
             if a["name"].endswith(".pyz")), None
        )
        if url and _auto_download_file(url, dest, "PCRC.pyz"):
            return dest
    except Exception as e:
        write_log(f"PCRC auto-download failed: {e}", "red", "INSTALL")
    return None


def _auto_download_bungee() -> Optional[Path]:
    bc = _cfg["bungeecord"]
    if not bc.get("enabled", False) or not _cfg["auto_install"].get("bungee_download", True):
        return None
    bd   = Path(bc["dir"]) if bc.get("dir") else _SCRIPT_DIR / "bungee"
    bd.mkdir(parents=True, exist_ok=True)
    dest = bd / "BungeeCord.jar"
    url  = "https://ci.md-5.net/job/BungeeCord/lastSuccessfulBuild/artifact/bootstrap/target/BungeeCord.jar"
    if _auto_download_file(url, dest, "BungeeCord.jar"):
        return dest
    return None


# ─────────────────────────────────────────────────────────────────────────────
#  SERVER SETUP  (vanilla jar, Carpet, EULA, creative mirror)
#
#  Rule: never modify an existing server.  New files only, and every write
#  inside a server folder is announced and confirmed first.
# ─────────────────────────────────────────────────────────────────────────────

_MC_VERSION   = "1.12.2"
_MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
_CARPET_API   = "https://api.github.com/repos/gnembon/carpetmod112/releases/latest"
_EULA_URL     = "https://aka.ms/MinecraftEULA"
_VANILLA_SHA1 = "886945bfb2b978778c3a0288fd7fab09d315b25f"   # official 1.12.2 server.jar


def _get_json(url: str) -> Any:
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "mortups"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def _download_vanilla(dest: Path) -> bool:
    """Download the official vanilla server jar and verify its SHA-1."""
    try:
        ver  = next(v for v in _get_json(_MANIFEST_URL)["versions"] if v["id"] == _MC_VERSION)
        info = _get_json(ver["url"])["downloads"]["server"]
        tmp  = dest.with_suffix(".part")
        if tmp.exists(): tmp.unlink()
        if not _auto_download_file(info["url"], tmp, f"vanilla {_MC_VERSION} server.jar"):
            return False
        if hashlib.sha1(tmp.read_bytes()).hexdigest() != info["sha1"]:
            tmp.unlink()
            write_log("Downloaded jar is corrupt (SHA-1 mismatch). Try again.", "red", "INSTALL")
            return False
        tmp.replace(dest)
        return True
    except Exception as e:
        write_log(f"Could not download vanilla {_MC_VERSION}: {e}", "red", "INSTALL")
        return False


def _has_carpet(jar: Path) -> bool:
    import zipfile
    try:
        with zipfile.ZipFile(jar) as z: return "carpet/CarpetServer.class" in z.namelist()
    except Exception:
        return False


def _build_carpet_jar(vanilla: Path, dest: Path) -> bool:
    """dest = vanilla jar with Carpet's patched classes on top.  vanilla is only read."""
    import zipfile
    try:
        rel  = _get_json(_CARPET_API)
        url  = next(a["browser_download_url"] for a in rel["assets"] if a["name"].endswith(".zip"))
        cz   = dest.parent / f"carpet_{rel['tag_name']}.zip"
        if not _auto_download_file(url, cz, f"Carpet {rel['tag_name']}"):
            return False
        tmp = dest.with_suffix(".part")
        with zipfile.ZipFile(cz) as carpet, zipfile.ZipFile(vanilla) as van, \
             zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            patched = set(carpet.namelist())
            for item in van.infolist():
                if item.filename not in patched:
                    out.writestr(item, van.read(item.filename))
            for item in carpet.infolist():
                out.writestr(item, carpet.read(item.filename))
        cz.unlink()
        tmp.replace(dest)
        write_log(f"Carpet jar built: {dest.name}  (original {vanilla.name} untouched)", "green", "INSTALL")
        return True
    except Exception as e:
        write_log(f"Could not build Carpet jar: {e}", "red", "INSTALL")
        return False


def _ensure_eula(sdir: Path) -> bool:
    eula = sdir / "eula.txt"
    if eula.is_file() and "eula=true" in eula.read_text(errors="replace").replace(" ", "").lower():
        return True
    write_log(f"[NOTICE] {sdir.name}: the Minecraft EULA is not accepted yet ({_EULA_URL}).", "yellow", "SETUP")
    write_log("Without it the server closes right after starting.", "yellow", "SETUP")
    if not _ask(f"Do you accept the Minecraft EULA? (writes eula.txt in {sdir})"):
        write_log("EULA not accepted — cannot start this server.", "red", "SETUP")
        return False
    eula.write_text("eula=true\n", encoding="utf-8")
    return True


def _prepare_server(sdir: Path, jar: str, carpet: bool, label: str) -> Optional[str]:
    """
    Make sure `sdir` can run.  Returns the jar name to launch, or None.
    Existing jars/worlds are never changed: Carpet goes into a new <jar>-carpet.jar.
    """
    jp = sdir / jar
    if not jp.is_file():
        write_log(f"[NOTICE] {label}: {jp} not found.", "yellow", "SETUP")
        if not _ask(f"Download vanilla {_MC_VERSION} server.jar from Mojang into {sdir}?", True):
            write_log("Put your server .jar there or fix server.jar/dir in the config.", "yellow", "SETUP")
            return None
        sdir.mkdir(parents=True, exist_ok=True)
        if not _download_vanilla(jp): return None

    if carpet and not _has_carpet(jp) and hashlib.sha1(jp.read_bytes()).hexdigest() != _VANILLA_SHA1:
        write_log(f"[NOTICE] {label}: {jar} is not vanilla {_MC_VERSION} (Forge/Spigot/modified?). "
                  "Carpet skipped so nothing breaks.", "yellow", "SETUP")
    elif carpet and not _has_carpet(jp):
        cj = sdir / f"{jp.stem}-carpet.jar"
        if not cj.is_file():
            write_log(f"[NOTICE] {label}: Carpet is on — building {cj.name} (your {jar} stays as is).", "yellow", "SETUP")
            if not _build_carpet_jar(jp, cj):
                write_log(f"Continuing WITHOUT Carpet ({jar}).", "yellow", "SETUP")
                cj = jp
        jp = cj

    return jp.name if _ensure_eula(sdir) else None


_SERVER_NAMES  = {"smp": "SMP", "mirror": "Mirror", "cmp": "CMP"}
_SERVER_COLORS = {"smp": "gold", "mirror": "aqua", "cmp": "light_purple"}
_SIDES         = ("mirror", "cmp")


def _side_dir(key: str) -> Optional[Path]:
    sd = _cfg[key].get("server_dir", "")
    if not sd: return None
    p = Path(sd)
    return p if p.is_absolute() else (_SCRIPT_DIR / p)


def _mirror_dir() -> Optional[Path]:
    return _side_dir("mirror")


def _level_name(server_dir: Path) -> str:
    """World folder name of a server (level-name in its server.properties)."""
    sp = server_dir / "server.properties"
    try:
        m = re.search(r"^level-name\s*=\s*(.+?)\s*$", sp.read_text(errors="replace"), re.M)
        if m: return m.group(1)
    except Exception: pass
    return "world"


def _world_pairs(mirror_dir: Path) -> List[Tuple[Path, Path]]:
    """(SMP folder, mirror folder) for the world and its Bukkit-style _nether/_the_end, if any."""
    src, dst = _level_name(SERVER_DIR), _level_name(mirror_dir)
    return [(SERVER_DIR / (src + sfx), mirror_dir / (dst + sfx)) for sfx in ("", "_nether", "_the_end")
            if (SERVER_DIR / (src + sfx)).is_dir()]


def _setup_side(key: str) -> bool:
    """
    First-run setup of the mirror (copy of the SMP) or the CMP (empty superflat).
    Only creates NEW files inside its own folder.
    """
    mc = _cfg[key]; md = _side_dir(key); label = _SERVER_NAMES[key]
    if not md: return True
    if md.resolve() == SERVER_DIR.resolve():
        write_log(f"{key}.server_dir is the main server folder — refusing to touch it.", "red", "SETUP")
        return False

    first = not (md / "server.properties").is_file()
    if first:
        what = "a COPY of the main world" if key == "mirror" else "an empty superflat creative world"
        write_log(f"[NOTICE] {label} server not set up yet: {md}", "yellow", "SETUP")
        if not _ask(f"Create the {label} server in {md} ({what})?", True):
            write_log(f"{label} setup skipped. Set {key}.enabled=false to stop this question.", "yellow", "SETUP")
            return False

    md.mkdir(parents=True, exist_ok=True)
    if not (md / "eula.txt").is_file() and (SERVER_DIR / "eula.txt").is_file() \
            and "eula=true" in (SERVER_DIR / "eula.txt").read_text(errors="replace").replace(" ", "").lower():
        shutil.copy2(SERVER_DIR / "eula.txt", md / "eula.txt")
        write_log(f"EULA already accepted on the main server — reused for the {label}.", "darkgray", "SETUP")
    jar = _prepare_server(md, mc.get("server_jar", "server.jar"), _sc.get("carpet", False), label)
    if not jar: return False
    mc["server_jar"] = jar

    if first:
        creative = mc.get("creative", True)
        props = {
            "server-port": mc.get("server_port", 25567),
            "enable-rcon": "true",
            "rcon.port": mc["rcon"]["port"],
            "rcon.password": mc["rcon"]["password"],
            "gamemode": 1 if creative else 0,
            "force-gamemode": "true" if creative else "false",
            "motd": f"{label} - mortups",
            "level-name": _level_name(SERVER_DIR) if key == "mirror" else "world",
        }
        if key == "cmp":
            props.update({"level-type": "FLAT", "generate-structures": "false",
                          "spawn-monsters": "false", "spawn-animals": "false", "spawn-npcs": "false"})
        (md / "server.properties").write_text(
            "".join(f"{k}={v}\n" for k, v in props.items()), encoding="utf-8")
        write_log(f"Wrote {md/'server.properties'} (port {props['server-port']}, RCON {props['rcon.port']}).", "green", "SETUP")
        if key == "mirror":
            for src, dst in _world_pairs(md):
                if not dst.exists():
                    shutil.copytree(str(src), str(dst))
                    write_log(f"Copied {src.name} -> mirror (main world untouched).", "green", "SETUP")
    return True


# ─────────────────────────────────────────────────────────────────────────────
#  7-ZIP DETECTION
# ─────────────────────────────────────────────────────────────────────────────

def _find_7zip() -> str:
    candidates: List[str]
    if IS_WINDOWS:
        candidates = [
            r"C:\Program Files\7-Zip\7z.exe",
            r"C:\Program Files (x86)\7-Zip\7z.exe",
        ]
    elif IS_MACOS:
        candidates = [
            "/usr/local/bin/7z",       # Intel Homebrew
            "/opt/homebrew/bin/7z",    # Apple Silicon Homebrew
            "/usr/local/bin/7za",
            "/opt/homebrew/bin/7za",
        ]
    else:
        candidates = [
            "/usr/bin/7z", "/usr/bin/7za",
            "/usr/local/bin/7z", "/usr/local/bin/7za",
            "/snap/bin/7zip",
        ]
    for p in candidates + list(_cfg.get("seven_zip_extra_paths", [])):
        if p and Path(p).is_file():
            return p
    for cmd in ("7z", "7za"):
        found = shutil.which(cmd)
        if found:
            return found
    return ""

SEVEN_ZIP = _find_7zip()


# ─────────────────────────────────────────────────────────────────────────────
#  RCON  ·  Source RCON Protocol
#  Packet: [4B LE: payload_len][4B LE: req_id][4B LE: type][body UTF-8][2 nulls]
# ─────────────────────────────────────────────────────────────────────────────

def _rcon_pkt(req_id: int, ptype: int, body: str) -> bytes:
    b = body.encode("utf-8")
    return struct.pack("<iii", 4+4+len(b)+2, req_id, ptype) + b + b"\x00\x00"


def _rcon_recv(sock: socket.socket) -> bytes:
    hdr = b""
    while len(hdr) < 4:
        c = sock.recv(4-len(hdr))
        if not c: return b""
        hdr += c
    n = struct.unpack_from("<i", hdr)[0]
    data = hdr
    while len(data) < 4+n:
        c = sock.recv(4+n-len(data))
        if not c: break
        data += c
    return data


def _rcon_to(host: str, port: int, pw: str, cmd: str) -> str:
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            sock.settimeout(5)
            sock.sendall(_rcon_pkt(1, 3, pw))
            auth = _rcon_recv(sock)
            if not auth or len(auth)<12 or struct.unpack_from("<i",auth,4)[0]==-1:
                return ""
            sock.sendall(_rcon_pkt(2, 2, cmd))
            resp = _rcon_recv(sock)
            if not resp or len(resp)<12: return ""
            return resp[12:-2].decode("utf-8", errors="replace").strip()
    except Exception:
        return ""


def invoke_rcon(cmd: str) -> str:
    r = _cfg["rcon"]
    return _rcon_to(r["host"], r["port"], r["password"], cmd)


def server_console(cmd: str) -> None:
    """
    Type a command into the SMP's own console.  In 1.12.2, RCON commands run on
    the RCON thread, in parallel with the world tick: save-all/save-off sent that
    way can crash the server (ConcurrentModificationException).  Console commands
    run on the server thread, so they are safe.
    """
    p = _st.proc
    try:
        p.stdin.write((cmd + "\n").encode()); p.stdin.flush()
    except Exception:
        invoke_rcon(cmd)   # no console (server not started by mortups)


def _forward_keyboard() -> None:
    """What you type in mortups' window still goes to the server console."""
    for line in sys.stdin:
        p = _st.proc
        if p and p.poll() is None and p.stdin:
            try: p.stdin.write(line.encode()); p.stdin.flush()
            except Exception: pass


def invoke_mirror_rcon(cmd: str) -> str:
    mr = _cfg["mirror"]["rcon"]
    return _rcon_to(mr["host"], mr["port"], mr["password"], cmd)


# ─────────────────────────────────────────────────────────────────────────────
#  PERMISSIONS
# ─────────────────────────────────────────────────────────────────────────────

def _in_ops(player: str) -> bool:
    f = SERVER_DIR / "ops.json"
    if not f.is_file(): return False
    try:
        return player.lower() in [o.get("name","").lower()
                                   for o in json.loads(f.read_text("utf-8"))]
    except Exception: return False


def cmd_allowed(player: str, command: str) -> Tuple[bool, bool]:
    """Returns (enabled, allowed). enabled=False means the command is off globally."""
    perms  = _cfg["permissions"]
    entry  = perms.get(command, {"enabled": True, "level": "everyone"})
    if not entry.get("enabled", True):
        return False, False
    level  = entry.get("level", "everyone").lower()
    if level == "everyone": return True, True
    if level == "ops":      return True, _in_ops(player)
    if level == "whitelist":
        return True, player.lower() in [p.lower() for p in perms.get("whitelist_players",[])]
    return True, True


# ─────────────────────────────────────────────────────────────────────────────
#  BACKUP
# ─────────────────────────────────────────────────────────────────────────────

_backup_lock = threading.Lock()


def backup_async(btype: str, name: str = "") -> None:
    """Back up in the background so chat bridge and commands keep working meanwhile."""
    if _backup_lock.locked():
        write_log("A backup is already running — this one is skipped.", "yellow", "BACKUP")
        return
    threading.Thread(target=new_backup, args=(btype, name), daemon=True, name="backup").start()


def new_backup(btype: str = "auto", name: str = "") -> str:
    with _backup_lock:   # one backup at a time; sync callers (stop/restore) wait for a running one
        return _new_backup(btype, name)


def _new_backup(btype: str, name: str) -> str:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    bc    = _cfg["backups"]
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    if name:
        safe  = re.sub(r'[\\/:*?"<>|]', "_", name.strip())
        fname = f"backup_{btype}_{safe}_{stamp}.7z"
    else:
        fname = f"backup_{btype}_{stamp}.7z"

    dest  = BACKUP_DIR / fname
    label = f"{S}b{name} {S}7({btype})" if name else f"{S}b{btype}"

    write_log(f"Starting backup ({btype}): {fname}", "cyan", "BACKUP")
    invoke_rcon(f"say {S}e[{S}6Backup{S}e] {S}7Starting: {label}{S}7...")
    server_console("save-all"); server_console("save-off")
    time.sleep(bc["save_all_wait_sec"])

    zr = subprocess.run(
        [SEVEN_ZIP,"a","-t7z",
         f"-mx={bc['compression_level']}", f"-mmt={bc['compression_threads']}",
         str(dest),"./"] + list(bc["exclusions"]),
        cwd=str(SERVER_DIR), capture_output=True,
    )
    server_console("save-on")

    if zr.returncode > 1 and dest.is_file():   # 0 ok, 1 warning (file in use), 2+ error
        dest.unlink()
    if dest.is_file():
        mb = round(dest.stat().st_size/1_048_576, 2)
        write_log(f"Backup OK: {fname} ({mb} MB)", "green", "BACKUP")
        invoke_rcon(f"say {S}a[{S}2Backup{S}a] {S}fDone! {S}e{fname} {S}7({mb} MB)")
        _mirror_admin(f"Backup: {fname} ({mb} MB)")
    else:
        write_log("Backup FAILED.", "red", "BACKUP")
        invoke_rcon(f"say {S}c[{S}4Backup{S}c] {S}fFailed. Check console.")

    _purge_old_backups()
    return fname


def _purge_old_backups() -> None:
    cutoff = time.time() - _cfg["backups"]["retention_days"] * 86_400
    for f in BACKUP_DIR.glob("*.7z"):
        try:
            if f.stat().st_mtime < cutoff:
                f.unlink()
                write_log(f"Purged: {f.name}", "darkgray", "BACKUP")
        except Exception: pass


def backup_list() -> List[Path]:
    files = list(BACKUP_DIR.glob("*.7z"))
    files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
    return files


# ─────────────────────────────────────────────────────────────────────────────
#  RESTORE
# ─────────────────────────────────────────────────────────────────────────────

def invoke_restore(bname: str, proc: subprocess.Popen) -> bool:
    if _backup_lock.locked():
        invoke_rcon(f"say {S}c[Restore] {S}fA backup is running — try again when it finishes.")
        return False
    bpath = BACKUP_DIR / bname
    if Path(bname).name != bname or not bname.endswith(".7z") or not bpath.is_file():
        invoke_rcon(f"say {S}c[{S}4Restore{S}c] {S}fNot found: {S}e{bname}")
        invoke_rcon(f"say {S}c[Restore] {S}fUse {S}e!backups {S}fto list files.")
        return False

    if subprocess.run([SEVEN_ZIP,"t",str(bpath)], capture_output=True).returncode != 0:
        invoke_rcon(f"say {S}c[Restore] {S}fBackup {S}e{bname} {S}fis corrupt — restore cancelled.")
        return False

    cds   = _cfg["backups"]["restore_countdown_sec"]
    steps = sorted({cds,4,3,2,1, *(x for x in(20,10,5) if 0<x<cds)}, reverse=True)
    prev  = cds+1
    for step in steps:
        invoke_rcon(f"say {S}c[{S}4Restore{S}c] {S}fRestarting in {S}e{step}s{S}f to restore: {S}b{bname}")
        w=prev-step
        if w>0: time.sleep(w)
        prev=step
    time.sleep(1)

    invoke_rcon(f"say {S}c[Restore] {S}fSaving and shutting down...")
    server_console("save-all"); time.sleep(3)

    snap = f"backup_pre-restore_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.7z"
    write_log(f"Pre-restore snapshot: {snap}", "cyan", "RESTORE")
    world_dirs = [str(SERVER_DIR/d) for d in ("world","world_nether","world_the_end")
                  if (SERVER_DIR/d).is_dir()]
    if world_dirs:
        subprocess.run([SEVEN_ZIP,"a","-t7z","-mx=1",
                        f"-mmt={_cfg['backups']['compression_threads']}",
                        str(BACKUP_DIR/snap)]+world_dirs, capture_output=True)

    _st.intentional_stop = True
    invoke_rcon("stop")

    for _ in range(45):
        if proc.poll() is not None: break
        time.sleep(1)
    if proc.poll() is None:
        try: proc.kill()
        except Exception: pass
        time.sleep(3)

    for folder in ("world","world_nether","world_the_end"):
        fp=SERVER_DIR/folder
        if fp.is_dir(): shutil.rmtree(fp, ignore_errors=True)

    if subprocess.run([SEVEN_ZIP,"x",str(bpath),f"-o{SERVER_DIR}","-y"], capture_output=True).returncode > 1:
        write_log(f"Restore FAILED extracting {bname}. Your previous world is in {snap}.", "red", "RESTORE")
    else:
        write_log("Restore complete.", "green", "RESTORE")
    _mirror_admin(f"Restored from: {bname}")
    return True


# ─────────────────────────────────────────────────────────────────────────────
#  LOG READER
#
#  Reads latest.log from a byte offset.  Processes each line with these
#  priorities (first match wins per line):
#
#  1. Graceful stop marker  ("Stopping the server")
#  2. Chat line  — manager commands (!help, !backup, ...) and plain chat
#  3. Join / leave events
#
#  Login is NOT read from the log (vanilla doesn't log player commands and
#  chat text could fake it) — see LOGIN SYSTEM, it uses /trigger via RCON.
#
#  IMPORTANT: !backups MUST precede !backup in _RE_CMD alternation to
#  avoid "!backups" matching as "!backup" with an extra "s".
# ─────────────────────────────────────────────────────────────────────────────

# /stop feedback from console ("Stopping the server"), RCON ("[Rcon: Stopping the server]")
# or an OP in game ("[Name: Stopping the server]").  Chat lines start with "<name>" so they never match.
_RE_STOP  = re.compile(r"/INFO\]: (?:\[[^\]<>]+: )?Stopping the server\]?\s*$")
_RE_CHAT  = re.compile(r"\[Server thread/INFO\][^:]*: <(\w+)> (.+)")
_RE_CMD   = re.compile(
    r"\[Server thread/INFO\][^:]*: <(\w+)>\s+"
    r"(!(?:help|backups|backup|restore|save|server|mirror|calc|seed|replay)(?!\S)(?:\s+.*)?)$"
)
_RE_JOIN  = re.compile(r"\[Server thread/INFO\][^:]*: (\w+) joined the game")
_RE_LEAVE = re.compile(r"\[Server thread/INFO\][^:]*: (\w+) left the game")


def read_log(pos: int, log_file: Optional[Path] = None) -> Tuple[List,List,List,List,List,bool,int]:
    """
    Returns: (cmds, joins, leaves, auth_events, chat_lines, graceful_stop, new_pos)
      cmds       : [(player, command, arg), ...]
      auth_events: [(player, "login"|"register", password), ...]
      chat_lines : [(player, message), ...]   for mirror forwarding
    """
    cmds: List=[]; joins: List=[]; leaves: List=[]; auth: List=[]; chat: List=[]
    graceful_stop = False

    lf = log_file or LOG_FILE
    if not lf.is_file():
        return cmds, joins, leaves, auth, chat, graceful_stop, pos

    try:
        with open(lf, "rb") as f:
            if f.seek(0,2) < pos: pos=0
            f.seek(pos); data=f.read()
        nl = data.rfind(b"\n")
        data = data[:nl+1] if nl >= 0 else b""
        pos += len(data)

        for line in data.decode("utf-8", errors="replace").splitlines():
            # Priority 2: graceful stop
            if _RE_STOP.search(line):
                graceful_stop = True

            # Priority 3: chat line
            elif m := _RE_CHAT.search(line):
                player, msg = m.group(1), m.group(2)
                if not msg.startswith("!"):
                    chat.append((player, msg))
                if m2 := _RE_CMD.search(line):
                    parts = m2.group(2).strip().split(None, 1)
                    cmds.append((m2.group(1), parts[0].lower(),
                                 parts[1].strip() if len(parts)>1 else ""))

            # Priority 4: join / leave
            elif m := _RE_JOIN.search(line):
                joins.append(m.group(1))
            elif m := _RE_LEAVE.search(line):
                leaves.append(m.group(1))

    except Exception:
        pass

    return cmds, joins, leaves, auth, chat, graceful_stop, pos


# ─────────────────────────────────────────────────────────────────────────────
#  NBT POSITION READER
#
#  Reads a player's saved position from world/playerdata/<UUID>.dat
#  (gzip-compressed NBT).  No external library needed — we search for the
#  "Pos" TAG_List binary header and unpack 3 big-endian doubles directly.
#
#  This gives us the player's DISCONNECTION position so we can teleport them
#  back to it if they drift in spectator mode.
# ─────────────────────────────────────────────────────────────────────────────

def _player_uuid(player: str) -> Optional[str]:
    """Look up player UUID from usercache.json (maintained by the server)."""
    uc = SERVER_DIR / "usercache.json"
    if not uc.is_file(): return None
    try:
        for entry in json.loads(uc.read_text(encoding="utf-8")):
            if entry.get("name","").lower() == player.lower():
                return entry.get("uuid")
    except Exception: pass
    return None


def _read_player_pos(player: str) -> Optional[Tuple[float, float, float]]:
    """
    Read the player's last saved position from their NBT playerdata file.

    NBT binary layout for the Pos tag (TAG_List of TAG_Double):
      \x09          — TAG_List (type ID 9)
      \x00\x03Pos   — name: 2-byte length + "Pos"
      \x06          — element type = TAG_Double (6)
      \x00\x00\x00\x03 — 3 elements
      [24 bytes]    — 3 × big-endian double = x, y, z
    """
    uuid = _player_uuid(player)
    if not uuid: return None

    nbt = SERVER_DIR / "world" / "playerdata" / f"{uuid}.dat"
    if not nbt.is_file(): return None

    try:
        with gzip.open(str(nbt), "rb") as f:
            data = f.read()

        needle = b'\x09\x00\x03Pos\x06\x00\x00\x00\x03'
        idx = data.find(needle)
        if idx == -1: return None

        x, y, z = struct.unpack(">ddd", data[idx+len(needle):idx+len(needle)+24])
        return (x, y, z)
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
#  SERVER.PROPERTIES HELPER
# ─────────────────────────────────────────────────────────────────────────────

def _ensure_gamemode3() -> None:
    """
    Set gamemode=3 in server.properties when the login system is enabled.
    This makes new players join in spectator mode BEFORE mortups even reacts,
    completely eliminating the brief survival window where items could be dropped.
    The change takes effect on the next server restart.
    """
    sp = SERVER_DIR / "server.properties"
    if not sp.is_file(): return
    try:
        lines   = sp.read_text(encoding="utf-8", errors="replace").splitlines()
        changed = False
        for i, line in enumerate(lines):
            if re.match(r"gamemode\s*=", line):
                if not re.match(r"gamemode\s*=\s*3", line):
                    lines[i] = "gamemode=3"
                    changed   = True
                break
        else:
            lines.append("gamemode=3")
            changed = True

        if changed:
            write_log("[NOTICE] Login needs gamemode=3 in server.properties (new players join frozen).", "yellow", "LOGIN")
            if not _ask(f"Change gamemode to 3 in {sp}? (a copy is saved as server.properties.bak)"):
                write_log("Left server.properties as is. Players get a short survival window on join.", "yellow", "LOGIN")
                return
            shutil.copy2(sp, sp.with_name("server.properties.bak"))
            sp.write_text("\n".join(lines)+"\n", encoding="utf-8")
            write_log(
                "Set gamemode=3 in server.properties for login system. "
                "Restart the server to apply.",
                "yellow", "LOGIN"
            )
    except Exception as e:
        write_log(f"Could not modify server.properties: {e}", "red", "LOGIN")


# ─────────────────────────────────────────────────────────────────────────────
#  LOGIN SYSTEM
#
#  DESIGN:
#    No teleport on join.  Minecraft already restores each player to their last
#    disconnection position automatically.  mortups applies spectator + blindness
#    IN PLACE, freezing the player exactly where they reconnected.
#
#    Movement prevention:
#      Spectator mode allows flying.  We combat this by reading the player's
#      position from their NBT file at join time and teleporting them back
#      every 0.5 s (the poll interval when login is active).
#
#    Authentication:
#      Players use /trigger register|login set <PIN> (vanilla, no OP,
#      invisible to others).  mortups reads the score via RCON every 0.5 s.
#
#    On successful auth:
#      gamemode survival  →  wait 300 ms  →  effect clear
#      NO teleport — the player is already at their correct position.
#
#    Accounts:
#      Stored in mortups_accounts.json as SHA-256(salt+password)+salt.
# ─────────────────────────────────────────────────────────────────────────────

_pending_login:    Dict[str, int]              = {}   # player_key -> failed attempts
_pending_pos:      Dict[str, Tuple[float,...]] = {}   # player_key -> freeze position


def _accts_load() -> Dict[str, Any]:
    if not _ACCOUNTS_FILE.is_file(): return {}
    try: return json.loads(_ACCOUNTS_FILE.read_text(encoding="utf-8"))
    except Exception: write_log("Could not read accounts file.", "red", "LOGIN"); return {}


def _accts_save(accts: Dict) -> None:
    try: _ACCOUNTS_FILE.write_text(json.dumps(accts, indent=2), encoding="utf-8")
    except Exception as e: write_log(f"Could not save accounts: {e}", "red", "LOGIN")


def _hash_pw(pw: str, salt: str) -> str:
    return hashlib.sha256((salt+pw).encode()).hexdigest()


def _bar(player: str, text: str, color: str = "yellow") -> None:
    """Actionbar message — only visible to the target player."""
    invoke_rcon(f"title {player} actionbar {json.dumps({'text': text, 'color': color})}")


def _login_freeze(player: str, is_registered: bool) -> None:
    """
    Freeze a player in place immediately after joining:
      1. Read their last position from the NBT playerdata file
      2. Apply spectator mode (prevents ALL inventory interaction)
      3. Apply blindness (prevents seeing surroundings and coordinates)
      4. Teleport to their saved position (counteracts any spectator drift)
      5. Show a private actionbar prompt (invisible to other players)
    """
    key = player.lower()

    # Read last known position from NBT before they can drift
    pos = _read_player_pos(player)
    if pos:
        _pending_pos[key] = pos
        invoke_rcon(f"tp {player} {pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f}")
        time.sleep(0.1)

    invoke_rcon(f"gamemode spectator {player}")

    if _cfg["login"].get("blindness", True):
        invoke_rcon(f"effect {player} minecraft:blindness 30 255 true")

    if is_registered:
        _bar(player, "Type /trigger login set <PIN> to enter.", "yellow")
    else:
        _bar(player, "Type /trigger register set <PIN> (numbers only) to create your account.", "yellow")


def _login_restore(player: str) -> None:
    """
    Restore an authenticated player to survival mode in place.
    No teleport — player is already at their correct position.
    """
    key = player.lower()
    _pending_pos.pop(key, None)

    invoke_rcon(f"gamemode survival {player}")
    time.sleep(0.3)   # let the server apply the gamemode change
    invoke_rcon(f"effect {player} clear")
    _bar(player, "Login successful! Welcome.", "green")


def _refresh_freeze(key: str) -> None:
    """Re-apply blindness and TP back to last position.  Called every 0.5 s."""
    if _cfg["login"].get("blindness", True):
        invoke_rcon(f"effect {key} minecraft:blindness 30 255 true")
    pos = _pending_pos.get(key)
    if pos:
        invoke_rcon(f"tp {key} {pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f}")


_pending_name: Dict[str, str] = {}   # player_key -> real name (case matters for scoreboards)


def _login_setup() -> None:
    """Create the trigger objectives once (scoreboard only — no files touched by mortups)."""
    for obj in ("login", "register"):
        invoke_rcon(f"scoreboard objectives add {obj} trigger")


def _arm_triggers(player: str) -> None:
    """Reset both triggers to 0 and let the player use them again."""
    for obj in ("login", "register"):
        invoke_rcon(f"scoreboard players set {player} {obj} 0")
        invoke_rcon(f"scoreboard players enable {player} {obj}")


def _poll_auth_triggers() -> List[Tuple[str, str, str]]:
    """
    Vanilla 1.12.2 does not log player commands, so /login can't be read from
    latest.log.  /trigger is vanilla, usable without OP and invisible to others:
    the PIN arrives as a score that we read via RCON.
    """
    events = []
    for key, name in list(_pending_name.items()):
        if key not in _pending_login: continue
        r = invoke_rcon(f"scoreboard players list {name}")
        for action, val in re.findall(r"- (login|register): (-?\d+)", r):
            if val != "0":
                events.append((name, action, val))
                _arm_triggers(name)
    return events


def process_auth_events(
    joins: List[str], leaves: List[str],
    auth_events: List[Tuple], log_pos: int
) -> None:
    """Handle all authentication events for one poll cycle."""
    if not _cfg["login"]["enabled"]: return

    accts = _accts_load()

    auth_events = list(auth_events) + _poll_auth_triggers()

    for player in joins:
        key = player.lower()
        _pending_login[key] = 0
        write_log(f"'{player}' joined — awaiting authentication.", "yellow", "LOGIN")
        _pending_name[key] = player
        _arm_triggers(player)
        _login_freeze(player, is_registered=(key in accts))

    for player in leaves:
        k = player.lower()
        _pending_login.pop(k, None)
        _pending_pos.pop(k, None)
        _pending_name.pop(k, None)

    lc  = _cfg["login"]
    max_att = lc.get("max_attempts", 5)

    for player, action, pw in auth_events:
        key = player.lower()
        if key not in _pending_login: continue   # already authed; ignore duplicate
        if not pw:
            _bar(player, f"Usage: /trigger {action} set <PIN>", "red"); continue

        if action == "register":
            if key in accts:
                _bar(player, "Already registered. Use /trigger login set <PIN>", "red"); continue
            salt = secrets.token_hex(16)
            accts[key] = {"salt": salt, "hash": _hash_pw(pw, salt)}
            _accts_save(accts)
            _pending_login.pop(key, None); _pending_name.pop(key, None)
            _login_restore(player)
            write_log(f"'{player}' registered and logged in.", "green", "LOGIN")

        elif action == "login":
            if key not in accts:
                _bar(player, "No account. Use /trigger register set <PIN>", "red"); continue
            entry = accts[key]
            if _hash_pw(pw, entry["salt"]) == entry["hash"]:
                _pending_login.pop(key, None); _pending_name.pop(key, None)
                _login_restore(player)
                write_log(f"'{player}' logged in.", "green", "LOGIN")
            else:
                fails = _pending_login.get(key, 0) + 1
                _pending_login[key] = fails
                remaining = max(0, max_att - fails) if max_att > 0 else "∞"
                _bar(player, f"Wrong password. Attempts left: {remaining}", "red")
                write_log(f"'{player}' wrong password (attempt {fails}).", "yellow", "LOGIN")
                if max_att > 0 and fails >= max_att:
                    invoke_rcon(f"kick {player} {lc.get('kick_message','Too many failed attempts.')}")
                    _pending_login.pop(key, None)
                    _pending_pos.pop(key, None)
                    write_log(f"'{player}' kicked: max attempts reached.", "yellow", "LOGIN")


def refresh_login_effects() -> None:
    """Re-apply blindness + TP for all pending players.  Called every 0.5 s."""
    if not _cfg["login"]["enabled"]: return
    for key in list(_pending_login):
        _refresh_freeze(key)


def _restore_online_pending() -> None:
    """Re-freeze players who were online when mortups started (e.g., after restart)."""
    if not _cfg["login"]["enabled"]: return
    accts = _accts_load()
    resp  = invoke_rcon("list")
    if not resp: return
    m = re.search(r"players online:\s*(.*)", resp, re.IGNORECASE)
    if not m or not m.group(1).strip(): return
    for player in [p.strip() for p in m.group(1).split(",") if p.strip()]:
        key = player.lower()
        _pending_login[key] = 0
        _pending_name[key] = player
        _arm_triggers(player)
        _login_freeze(player, is_registered=(key in accts))


# ─────────────────────────────────────────────────────────────────────────────
#  CALCULATOR
#
#  Safe expression evaluator using Python's AST module.
#  Only numbers, basic arithmetic operators, and parentheses are allowed.
#  No exec(), no eval(), no imports, no attribute access.
# ─────────────────────────────────────────────────────────────────────────────

_CALC_OPS = {
    _ast_mod.Add:  operator.add,
    _ast_mod.Sub:  operator.sub,
    _ast_mod.Mult: operator.mul,
    _ast_mod.Div:  operator.truediv,
    _ast_mod.Pow:  operator.pow,
    _ast_mod.Mod:  operator.mod,
    _ast_mod.USub: operator.neg,
    _ast_mod.UAdd: operator.pos,
}


def _safe_calc(expr: str) -> str:
    """
    Evaluate a mathematical expression safely.
    Supports: + - * / ^ ** % ( )  and numeric literals.
    Returns the result as a string, or an error message.
    """
    # Replace ^ with ** for user convenience
    expr = expr.replace("^", "**")
    try:
        tree = _ast_mod.parse(expr.strip(), mode="eval")

        def _eval(node):
            if isinstance(node, _ast_mod.Expression):
                return _eval(node.body)
            if isinstance(node, _ast_mod.Constant):
                if isinstance(node.value, (int, float)):
                    return node.value
                raise ValueError("Only numbers allowed")
            if isinstance(node, _ast_mod.BinOp):
                op = type(node.op)
                if op not in _CALC_OPS:
                    raise ValueError(f"Unsupported operator: {op.__name__}")
                left, right = _eval(node.left), _eval(node.right)
                # 9^9^9^9 would freeze the whole manager computing a giant integer
                if op is _ast_mod.Pow and (abs(right) > 1000 or (abs(left) > 10000 and abs(right) > 20)):
                    raise ValueError("number too big")
                if op is _ast_mod.Mult and isinstance(left, int) and isinstance(right, int) \
                        and left.bit_length() + right.bit_length() > 4000:
                    raise ValueError("number too big")
                return _CALC_OPS[op](left, right)
            if isinstance(node, _ast_mod.UnaryOp):
                op = type(node.op)
                if op not in _CALC_OPS:
                    raise ValueError(f"Unsupported operator: {op.__name__}")
                return _CALC_OPS[op](_eval(node.operand))
            raise ValueError(f"Unsupported expression: {type(node).__name__}")

        result = _eval(tree)
        if isinstance(result, float):
            if result != result:           # NaN
                return "Error: result is NaN"
            if abs(result) == float("inf"):
                return "Error: infinite result"
            if result.is_integer():
                return str(int(result))
            return str(round(result, 8)).rstrip("0").rstrip(".")
        return str(result)

    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error: {e}"


# ─────────────────────────────────────────────────────────────────────────────
#  MIRROR SERVER
# ─────────────────────────────────────────────────────────────────────────────

_side_procs:   Dict[str, Optional[subprocess.Popen]] = {k: None for k in _SIDES}
_side_log_pos: Dict[str, int]   = {k: 0 for k in _SIDES}
_side_started: Dict[str, float] = {k: 0.0 for k in _SIDES}


def side_rcon(key: str, cmd: str) -> str:
    r = _cfg[key]["rcon"]
    return _rcon_to(r["host"], r["port"], r["password"], cmd)


def side_running(key: str) -> bool:
    p = _side_procs.get(key)
    return p is not None and p.poll() is None


def side_start(key: str) -> str:
    mc = _cfg[key]; sdp = _side_dir(key); label = _SERVER_NAMES[key]
    if not sdp: return f"{key}.server_dir is not configured."
    jar = mc.get("server_jar", "server.jar")
    if not (sdp/jar).is_file(): return f"{label} jar not found: {sdp/jar}"
    if side_running(key): return f"{label} already running."
    ram = mc.get("server_ram_gb", 2); java = mc.get("server_java_exe", "java")
    try:
        # Own console: output goes to its logs/latest.log, and it doesn't steal the manager's keyboard.
        _side_procs[key] = subprocess.Popen(
            [java, f"-Xmx{ram}G", f"-Xms{ram}G", "-jar", jar, "nogui"], cwd=str(sdp),
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return f"Could not start {label} ({java}): {e}"
    _side_log_pos[key] = 0; _side_started[key] = time.time()
    write_log(f"{label} started (PID {_side_procs[key].pid}).", "blue", "MIRROR")
    return f"{label} started (PID {_side_procs[key].pid})."


def side_stop(key: str) -> str:
    side_rcon(key, "stop")
    p = _side_procs.get(key)
    if p:
        try: p.wait(timeout=30)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        _side_procs[key] = None
    return f"{_SERVER_NAMES[key]} stopped."


def side_status(key: str) -> str:
    r = side_rcon(key, "list"); label = _SERVER_NAMES[key]
    return f"{label} online. {r}" if r else f"{label} offline or RCON unreachable."


def mirror_start()  -> str: return side_start("mirror")
def mirror_stop()   -> str: return side_stop("mirror")
def mirror_status() -> str: return side_status("mirror")


def _mirror_admin(msg: str) -> None:
    mc=_cfg["mirror"]
    if mc["enabled"] and mc.get("sync_admin",False):
        invoke_mirror_rcon(f"say {mc.get('prefix','[Main]')} [Admin] {msg}")


def mirror_sync_world() -> str:
    mc=_cfg["mirror"]
    if not mc.get("world_sync_enabled",False):
        return "World sync is disabled (mirror.world_sync_enabled = false)."
    mirror_dir=_mirror_dir()
    if not mirror_dir: return "mirror.server_dir not configured."
    if not mirror_dir.is_dir(): return f"Mirror directory not found: {mirror_dir}"
    pairs = _world_pairs(mirror_dir)
    if not pairs:
        return (f"SMP world not found: {SERVER_DIR / _level_name(SERVER_DIR)} "
                "(level-name in server.properties). Nothing was changed.")
    if side_rcon("mirror", "list") and not side_running("mirror"):
        return "The mirror is running but wasn't started by mortups — stop it first. Nothing was changed."
    write_log("World sync: saving main server...", "cyan", "MIRROR")
    was_running = side_running("mirror")
    if was_running: mirror_stop(); time.sleep(5)
    copied=[]
    with _backup_lock:   # never at the same time as a backup (both pause SMP saving)
        # Pause SMP autosave so no chunk is half-written while we copy; console = safe thread
        server_console("save-off"); server_console("save-all")
        time.sleep(_cfg["backups"].get("save_all_wait_sec", 5))
        try:
            for src, dst in pairs:
                if dst.is_dir(): shutil.rmtree(dst, ignore_errors=True)
                try:
                    shutil.copytree(str(src), str(dst), ignore=shutil.ignore_patterns("session.lock"))
                    copied.append(f"{src.name} -> {dst.name}")
                except Exception as e: write_log(f"Failed to copy {src.name}: {e}","red","MIRROR")
        finally:
            server_console("save-on")
    if was_running: time.sleep(2); mirror_start()
    return f"World sync done. Copied: {', '.join(copied) or 'none'}."


# ─────────────────────────────────────────────────────────────────────────────
#  CHAT BRIDGE  —  SMP ⇄ mirror ⇄ CMP in game, and each one ⇄ its Discord channel
# ─────────────────────────────────────────────────────────────────────────────

def _server_rcon(key: str, cmd: str) -> str:
    return invoke_rcon(cmd) if key == "smp" else side_rcon(key, cmd)


def _server_up(key: str) -> bool:
    return (_st.proc is not None and _st.proc.poll() is None) if key == "smp" else side_running(key)


def _tellraw(key: str, tag: str, color: str, text: str) -> None:
    # tellraw + json.dumps: the player's text can't break out of the command
    _server_rcon(key, "tellraw @a " + json.dumps(
        ["", {"text": f"[{tag}] ", "color": color}, {"text": text, "color": "white"}]))


def _md(text: str) -> str:
    """Escape Discord markdown so player text is shown literally."""
    return re.sub(r"([\\*_~`|>])", r"\\\1", text)


def bridge_out(key: str, chats: List, joins: List, leaves: List) -> None:
    br = _cfg["bridge"]
    if not br.get("enabled", True): return
    name = _SERVER_NAMES[key]
    msgs = [(f"<{p}> {m}", f"**{_md(p)}**: {_md(m)}") for p, m in chats]
    if br.get("joins_leaves", True):
        msgs += [(f"{p} joined", f"➕ **{_md(p)}** joined {name}") for p in joins]
        msgs += [(f"{p} left",   f"➖ **{_md(p)}** left {name}")   for p in leaves]
    for game_text, discord_text in msgs:
        if br.get("ingame", True):
            for other in ("smp",) + _SIDES:
                if other != key and (other == "smp" or _cfg[other].get("enabled", False)) and _server_up(other):
                    _tellraw(other, name, _SERVER_COLORS[key], game_text)
        discord_send(discord_text, key, chat=True)


def bridge_poll_sides() -> None:
    """Read the mirror/CMP logs and forward their chat."""
    for key in _SIDES:
        if not (_cfg[key].get("enabled", False) and side_running(key)): continue
        if time.time() - _side_started[key] < 15: continue   # wait until it rotated its old latest.log
        lf = _side_dir(key) / "logs" / "latest.log"
        _, joins, leaves, _, chats, _, _side_log_pos[key] = read_log(_side_log_pos[key], lf)
        bridge_out(key, chats, joins, leaves)


# ─────────────────────────────────────────────────────────────────────────────
#  BUNGEECORD MANAGER
#
#  BungeeCord is a Minecraft proxy that enables seamless server switching.
#  With BungeeCord running, !server and !mirror teleport players between
#  servers instead of kicking them with an address to copy-paste.
#
#  When BungeeCord is NOT running, !server and !mirror show the address
#  and kick the player so they can reconnect manually.
# ─────────────────────────────────────────────────────────────────────────────

class _BungeeManager:
    """Manages a BungeeCord proxy instance."""

    _JAR_URL = (
        "https://ci.md-5.net/job/BungeeCord/lastSuccessfulBuild"
        "/artifact/bootstrap/target/BungeeCord.jar"
    )

    def __init__(self):
        self.proc:        Optional[subprocess.Popen] = None
        self._stdin_lock: threading.Lock             = threading.Lock()

    def _bcfg(self) -> dict:
        return _cfg.get("bungeecord", {})

    def _bd(self) -> Path:
        d = self._bcfg().get("dir","")
        return Path(d) if d else _SCRIPT_DIR/"bungee"

    def _jar(self) -> Path:
        return self._bd()/"BungeeCord.jar"

    def _gen_config(self) -> None:
        bd  = self._bd(); bd.mkdir(parents=True, exist_ok=True)
        bc  = self._bcfg()
        cfg = self._bd()/"config.yml"
        if cfg.is_file(): return    # don't overwrite existing config
        pp  = bc.get("proxy_port",25565)
        mp  = bc.get("main_port",25566)
        mrp = bc.get("mirror_port",25567)
        om  = str(bc.get("online_mode",True)).lower()
        cfg.write_text(
            f"server_connect_timeout: 5000\n"
            f"listeners:\n"
            f"- host: 0.0.0.0:{pp}\n"
            f"  motd: '&1Minecraft'\n"
            f"  tab_list: GLOBAL_PING\n"
            f"  query_enabled: false\n"
            f"  proxy_protocol: false\n"
            f"  priorities:\n"
            f"  - main\n"
            f"  bind_local_address: true\n"
            f"  forced_hosts: {{}}\n"
            f"  max_players: 100\n"
            f"  force_default_server: true\n"
            f"servers:\n"
            f"  main:\n"
            f"    motd: '&1Main'\n"
            f"    address: localhost:{mp}\n"
            f"    restricted: false\n"
            f"  mirror:\n"
            f"    motd: '&1Mirror'\n"
            f"    address: localhost:{mrp}\n"
            f"    restricted: false\n"
            f"groups: {{}}\npermissions: {{}}\n"
            f"network_compression_threshold: 256\n"
            f"connection_throttle: 4000\n"
            f"connection_throttle_limit: 3\n"
            f"log_commands: false\n"
            f"online_mode: {om}\n"
            f"forge_support: false\n"
            f"disabled_commands:\n- disabledcommandhere\n"
            f"prevent_proxy_connections: false\n"
            f"player_limit: -1\n"
            f"timeout: 30000\n"
            f"log_pings: true\n"
            f"ip_forward: true\n",
            encoding="utf-8"
        )
        (self._bd()/"plugins").mkdir(exist_ok=True)
        write_log(f"Generated BungeeCord config.yml at {cfg}", "green", "BUNGEE")
        write_log(
            f"NOTE: Change server-port to {self._bcfg().get('main_port',25566)} "
            "in your main server.properties, then restart.",
            "yellow", "BUNGEE"
        )

    def _pipe_output(self) -> None:
        if not self.proc: return
        try:
            for raw in self.proc.stdout:
                line=raw.decode("utf-8",errors="replace").rstrip()
                if line: write_log(line,"blue","BUNGEE")
        except Exception: pass

    def start(self) -> str:
        if self.proc and self.proc.poll() is None:
            return "BungeeCord is already running."
        jar = self._jar()
        if not jar.is_file():
            if not _auto_download_bungee():
                return "BungeeCord.jar not found and download failed."
        self._gen_config()
        bc   = self._bcfg()
        java = bc.get("java_exe","java")
        try:
            self.proc = subprocess.Popen(
                [java,"-jar",str(jar)],
                cwd=str(self._bd()),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            threading.Thread(target=self._pipe_output, daemon=True, name="bungee-pipe").start()
            write_log(f"BungeeCord started (PID {self.proc.pid}).", "blue", "BUNGEE")
            return f"BungeeCord started (PID {self.proc.pid})."
        except Exception as e:
            return f"Failed to start BungeeCord: {e}"

    def _send_cmd(self, cmd: str) -> None:
        """Write a command to BungeeCord's stdin."""
        if not self.proc or self.proc.poll() is not None: return
        with self._stdin_lock:
            try:
                self.proc.stdin.write((cmd+"\n").encode())
                self.proc.stdin.flush()
            except Exception: pass

    def transfer(self, player: str, server: str) -> bool:
        """Transfer a player to a BungeeCord backend server."""
        if not self.is_alive(): return False
        self._send_cmd(f"send {player} {server}")
        return True

    def stop(self) -> str:
        if not self.proc or self.proc.poll() is not None:
            return "BungeeCord is not running."
        self._send_cmd("end")
        try: self.proc.wait(timeout=10)
        except Exception:
            try: self.proc.kill()
            except Exception: pass
        write_log("BungeeCord stopped.", "blue", "BUNGEE")
        return "BungeeCord stopped."

    def status(self) -> str:
        if self.proc and self.proc.poll() is None:
            return f"Running (PID {self.proc.pid})."
        return "Not running."

    def is_alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None


_bungee = _BungeeManager()


# ─────────────────────────────────────────────────────────────────────────────
#  PCRC MANAGER  (Replay Recorder)
# ─────────────────────────────────────────────────────────────────────────────

_PCRC_DEPS = [("cryptography", "cryptography"), ("requests", "requests"), ("pynbt", "pynbt"),
              ("redbaron", "redbaron"), ("colorlog", "colorlog"), ("ruamel.yaml", "ruamel.yaml")]


class _PCRCManager:
    def __init__(self):
        self.proc:           Optional[subprocess.Popen] = None
        self._restart_count: int  = 0
        self._running:       bool = False

    def _pcfg(self) -> dict: return _cfg["pcrc"]

    def _resolve_pyz(self) -> Optional[Path]:
        pc  = self._pcfg()
        pyz = pc.get("pyz_path","")
        if pyz and Path(pyz).is_file(): return Path(pyz)
        wd  = Path(pc["work_dir"]) if pc.get("work_dir") else _SCRIPT_DIR/"pcrc"
        auto = wd/"PCRC.pyz"
        return auto if auto.is_file() else None

    def _wd(self) -> Path:
        pc = self._pcfg()
        return Path(pc["work_dir"]) if pc.get("work_dir") else _SCRIPT_DIR/"pcrc"

    def _prepare(self) -> Optional[str]:
        """Install PCRC's libraries and write its config.json.  Returns an error to show, or None."""
        for pkg, imp in _PCRC_DEPS:
            if not _pip_install(pkg, imp):
                return f"Could not install {pkg} (PCRC needs it). Try: python -m pip install {pkg}"
        wd = self._wd(); wd.mkdir(parents=True, exist_ok=True)
        cfgf = wd / "config.json"
        if cfgf.is_file():
            try: auth = json.loads(cfgf.read_text(encoding="utf-8")).get("authenticate_type", "offline")
            except Exception: auth = "offline"
        else:
            sp = SERVER_DIR / "server.properties"
            props = sp.read_text(errors="replace") if sp.is_file() else ""
            auth = "offline" if re.search(r"^online-mode\s*=\s*false", props, re.M) else "microsoft"
            cfgf.write_text(json.dumps({
                "authenticate_type": auth, "username": self._pcfg().get("username", "PCRC_bot"),
                "store_token": True, "address": "127.0.0.1", "port": _server_port(),
                "server_name": "SMP", "initial_version": "1.12.2",
            }, indent=4), encoding="utf-8")
            write_log(f"[NOTICE] PCRC config created ({auth} account): {cfgf}", "yellow", "PCRC")
        if auth == "microsoft" and not (wd / "token.json").is_file():
            return ("PCRC needs its own Minecraft account (the server is premium) and it isn't logged in yet. "
                    f"Once, on the server PC: open a console in {wd} and run  \"{sys.executable}\" PCRC.pyz  "
                    "then follow the Microsoft link, and type exit when it says it is logged in. "
                    "After that !replay start works.")
        return None

    def _launch(self, pyz: Path) -> None:
        self.proc = subprocess.Popen(
            [sys.executable, str(pyz)] + list(self._pcfg().get("extra_args", [])), cwd=str(self._wd()),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self._send("start")   # PCRC waits for "start" on its console before recording
        threading.Thread(target=self._pipe, daemon=True, name="pcrc-pipe").start()

    def _send(self, line: str) -> None:
        try:
            self.proc.stdin.write((line + "\n").encode()); self.proc.stdin.flush()
        except Exception: pass

    def _pipe(self) -> None:
        if not self.proc: return
        try:
            for raw in self.proc.stdout:
                line=raw.decode("utf-8",errors="replace").rstrip()
                if line: write_log(line,"blue","PCRC")
        except Exception: pass

    def start(self) -> str:
        if self.proc and self.proc.poll() is None:
            return "PCRC is already running."
        pyz = self._resolve_pyz()
        if pyz is None:
            dl = _auto_download_pcrc()
            if dl: pyz = dl
            else: return ("PCRC.pyz not found. Set pcrc.pyz_path in config, "
                          "or set auto_install.pcrc_download = true.")
        pc  = self._pcfg()
        err = self._prepare()
        if err:
            write_log(err, "yellow", "PCRC"); return err
        try: self._launch(pyz)
        except Exception as e: return f"Failed to launch PCRC: {e}"
        self._running = True; self._restart_count = 0
        if pc.get("auto_restart",False):
            threading.Thread(target=self._watch, daemon=True, name="pcrc-watch").start()
        write_log(f"PCRC started (PID {self.proc.pid}).", "blue", "PCRC")
        return f"PCRC started (PID {self.proc.pid})."

    def _watch(self) -> None:
        pc=self._pcfg()
        while self._running:
            if self.proc and self.proc.poll() is not None:
                code=self.proc.returncode
                max_r=pc.get("max_restarts",3); cool=pc.get("restart_cooldown_sec",15)
                self._restart_count+=1
                if max_r>0 and self._restart_count>max_r:
                    write_log(f"PCRC exited ({code}). Max restarts reached.","yellow","PCRC")
                    discord_send(f"⏹️ **PCRC stopped** (exit `{code}`). Max restarts reached.")
                    self._running=False; break
                write_log(f"PCRC exited ({code}). Restarting in {cool}s...","yellow","PCRC")
                discord_send(f"🔄 **PCRC crashed**. Restarting in {cool}s...")
                time.sleep(cool)
                if not self._running: break
                pyz=self._resolve_pyz()
                if pyz is None: break
                try:
                    self._launch(pyz)
                    write_log(f"PCRC restarted (PID {self.proc.pid}).","blue","PCRC")
                except Exception as e: write_log(f"PCRC restart failed: {e}","red","PCRC"); break
            time.sleep(2)

    def stop(self) -> str:
        self._running=False; self._restart_count=0
        if not self.proc or self.proc.poll() is not None: return "PCRC is not running."
        try:
            self._send("stop"); self._send("exit")   # lets PCRC finish writing the .mcpr
            self.proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except Exception:
            try: self.proc.kill()
            except Exception: pass
        write_log("PCRC stopped.", "blue", "PCRC")
        return "PCRC stopped."

    def status(self) -> str:
        if self.proc and self.proc.poll() is None:
            wd=Path(_cfg["pcrc"].get("work_dir","")) if _cfg["pcrc"].get("work_dir") else _SCRIPT_DIR/"pcrc"
            return f"Running (PID {self.proc.pid}) — recordings in: {wd}"
        return "Not running."

    def is_alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None


_pcrc = _PCRCManager()


# ─────────────────────────────────────────────────────────────────────────────
#  HELP TEXT
# ─────────────────────────────────────────────────────────────────────────────

def _ingame_help(player: str) -> None:
    """Send available commands to the player via say (all see it; shows context-aware list)."""
    perms = _cfg["permissions"]
    bc    = _cfg["backups"]
    mr    = _cfg["mirror"]
    lc    = _cfg["login"]
    calc  = _cfg["calculator"]
    sd    = _cfg["seed"]
    pcrc  = _cfg["pcrc"]
    bu    = _cfg["bungeecord"]

    lines = [f"{S}6[mortups v{_VERSION}] {S}eAvailable commands:"]
    def _add(cmd,desc,feature_on=True):
        e,_ = cmd_allowed(player, cmd)
        if e and feature_on:
            lines.append(f"{S}a!{cmd} {S}f— {desc}")

    _add("help",    "Show this list")
    _add("save",    "Force-save the world now")
    if bc.get("enabled",True):
        _add("backup",  "Create a manual backup  [optional name]")
        _add("backups", "List available backups")
        _add("restore", "Restore from a backup  <filename>  (restarts server)")
    _add("server",  "Transfer to main server",   bu.get("enabled",False) or True)
    _add("mirror",  "Transfer to mirror server", mr.get("enabled",False))
    _add("calc",    "Calculator  <expression>",  calc.get("enabled",True))
    _add("seed",    "Show world seed (private)",  sd.get("enabled",True))
    _add("replay",  "Control PCRC recorder  start/stop/status", pcrc.get("enabled",False))
    if lc.get("enabled",False):
        lines.append(f"{S}a/trigger login set {S}7<PIN> {S}f— Log in (private)")
        lines.append(f"{S}a/trigger register set {S}7<PIN> {S}f— Create account (private)")

    for line in lines:
        invoke_rcon(f"say {line}")


def _discord_help() -> str:
    dc   = _cfg["discord"]
    pfx  = dc.get("command_prefix","!")
    bc   = _cfg["backups"]
    mr   = _cfg["mirror"]
    pcrc = _cfg["pcrc"]
    bot  = _cfg["bot_control"]
    bu   = _cfg["bungeecord"]
    calc = _cfg["calculator"]
    sd   = _cfg["seed"]

    parts = [f"**mortups v{_VERSION} — Command Reference**\n"]
    parts += ["**Server**",
              f"`{pfx}status` — Online status + player list",
              f"`{pfx}say <msg>` — Send a message in-game",
              f"`{pfx}start` / `{pfx}stop` / `{pfx}restart`",
              f"`{pfx}test` — Debug info"]
    if bc.get("enabled",True):
        parts += ["\n**Backups**",
                  f"`{pfx}backup [name]` — Manual backup",
                  f"`{pfx}backups` — List backups",
                  f"`{pfx}restore <file>` — Restore (restarts)"]
    if mr.get("enabled",False):
        parts += ["\n**Mirror**",
                  f"`{pfx}mirror status / sync / start / stop`"]
    if bu.get("enabled",False):
        parts += ["\n**BungeeCord**",
                  f"`{pfx}bungee start / stop / status`"]
    if _cfg["cmp"].get("enabled",False):
        parts += ["\n**CMP**", f"`{pfx}cmp status / start / stop`"]
    if pcrc.get("enabled",False):
        parts += ["\n**PCRC (Replay)**",
                  f"`{pfx}replay start / stop / status`"]
    if bot.get("enabled",False):
        parts += ["\n**Carpet Bots**",
                  f"`{pfx}bot list / spawn / kill / action`"]
    if calc.get("enabled",True):
        parts += ["\n**Calculator**", f"`{pfx}calc <expression>` (in-game only)"]
    if sd.get("enabled",True):
        parts += ["\n**World Seed**", f"`!seed` (in-game only, private)"]

    return "\n".join(parts)


# ─────────────────────────────────────────────────────────────────────────────
#  HIBERNATE  — tiny fake server on the game port while the real one sleeps
# ─────────────────────────────────────────────────────────────────────────────

def _server_port() -> int:
    sp = SERVER_DIR / "server.properties"
    try:
        m = re.search(r"^server-port\s*=\s*(\d+)", sp.read_text(errors="replace"), re.M)
        return int(m.group(1)) if m else 25565
    except Exception:
        return 25565


def _mc_varint(n: int) -> bytes:
    out = b""
    while True:
        b = n & 0x7F; n >>= 7
        if n: out += bytes([b | 0x80])
        else: return out + bytes([b])


def _mc_read_varint(sock: socket.socket) -> int:
    n = shift = 0
    for _ in range(5):
        c = sock.recv(1)
        if not c: raise ConnectionError
        n |= (c[0] & 0x7F) << shift; shift += 7
        if not c[0] & 0x80: return n
    raise ValueError("bad varint")


def _mc_read_packet(sock: socket.socket) -> bytes:
    n = _mc_read_varint(sock)
    if not 0 < n < 4096: raise ValueError("bad packet")
    data = b""
    while len(data) < n:
        c = sock.recv(n - len(data))
        if not c: raise ConnectionError
        data += c
    return data


def _mc_send(sock: socket.socket, pid: int, payload: bytes) -> None:
    body = _mc_varint(pid) + payload
    sock.sendall(_mc_varint(len(body)) + body)


def _mc_str(text: str) -> bytes:
    b = text.encode("utf-8")
    return _mc_varint(len(b)) + b


def _hibernate_wait() -> bool:
    """Block until a player tries to join or Discord sends !start.  True = wake up."""
    hb = _cfg["hibernate"]; port = _server_port()
    for attempt in range(15):                   # the port takes a moment to free after java exits
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", port)); srv.listen(5); srv.settimeout(1.0)
            break
        except OSError as e:
            srv.close(); time.sleep(2)
            if attempt == 14:
                write_log(f"Hibernate: cannot listen on port {port} ({e}). Waking up now.", "red", "HIBERNATE")
                return True
    write_log(f"Hibernating — waiting for a player on port {port} (or Discord !start).", "cyan", "HIBERNATE")
    try:
        while True:
            try:
                dcmd, dauthor = _dcmd_queue.get_nowait()
                if dcmd in ("start", "restart"):
                    write_log(f"Woken up by Discord ({dauthor}).", "cyan", "HIBERNATE"); return True
            except _queue_mod.Empty: pass
            try: conn, addr = srv.accept()
            except socket.timeout: continue
            with conn:
                try:
                    conn.settimeout(3)
                    hs = _mc_read_packet(conn)          # handshake: id, proto, host, port, next_state
                    next_state = hs[-1]
                    if next_state == 1:                 # server list ping
                        _mc_read_packet(conn)
                        status = {"version": {"name": "1.12.2", "protocol": 340},
                                  "players": {"max": 0, "online": 0},
                                  "description": {"text": hb.get("motd", "Sleeping")}}
                        _mc_send(conn, 0, _mc_str(json.dumps(status)))
                        ping = _mc_read_packet(conn)
                        _mc_send(conn, 1, ping[1:])
                    elif next_state == 2:               # someone wants to play
                        _mc_send(conn, 0, _mc_str(json.dumps({"text": hb.get("wake_message", "Waking up...")})))
                        write_log(f"Join attempt from {addr[0]} — waking up.", "cyan", "HIBERNATE")
                        return True
                except Exception:
                    pass
    finally:
        srv.close()


# ─────────────────────────────────────────────────────────────────────────────
#  SHARED STATE
# ─────────────────────────────────────────────────────────────────────────────

class _St:
    proc:             Optional[subprocess.Popen] = None
    discord_restart:  bool = False
    intentional_stop: bool = False
    hibernating:      bool = False

_st           = _St()
_crash_count: int = 0


def _has_crash_report(since: float) -> bool:
    cr = SERVER_DIR/"crash-reports"
    if not cr.is_dir(): return False
    for f in cr.iterdir():
        try:
            if f.is_file() and f.stat().st_mtime > since: return True
        except Exception: pass
    return False


# ─────────────────────────────────────────────────────────────────────────────
#  DISCORD BOT
# ─────────────────────────────────────────────────────────────────────────────

_dcmd_queue:      _queue_mod.Queue                = _queue_mod.Queue()
_restore_pending: Dict[Tuple[int, str], float]    = {}
_discord_send_fn: Optional[Callable[...,Any]]    = None
_spawned_bots:    Set[str]                        = set()


_sync_pending: Dict[int, float] = {}   # Discord channel id -> when !sync was asked


def _sync_needs_confirm(channel_id: int, confirmed: bool, pfx: str) -> Optional[str]:
    """!sync wipes the mirror's world: ask first, run only on '<sync> confirm' within 60 s."""
    if not confirmed:
        _sync_pending[channel_id] = time.time()
        return ("⚠️ **Sync** replaces the mirror world with a fresh copy of the SMP. "
                "The mirror restarts and **everything built there since the last sync is lost**.\n"
                f"To go ahead, type `{pfx}sync confirm` (mirror channel) or `{pfx}mirror sync confirm` within 60 s.")
    if time.time() - _sync_pending.pop(channel_id, 0) > 60:
        return f"⌛ Nothing to confirm. Type `{pfx}sync` first."
    return None


def discord_send(msg: str, key: str = "smp", chat: bool = False) -> None:
    """key = which server (smp / mirror / cmp).  chat=True: bridge message."""
    if _discord_send_fn:
        try: _discord_send_fn(msg, key, chat)
        except Exception: pass


def _start_discord_bot() -> None:
    dcfg = _cfg["discord"]
    if not dcfg["enabled"]: return

    if not _auto_install_discord():
        write_log("Discord bot cannot start: discord.py unavailable.", "red", "DISCORD")
        return

    import discord, asyncio as _aio

    token = dcfg.get("bot_token","")
    def _cid(name: str) -> int:
        try: return int(dcfg.get(name) or 0)
        except (TypeError, ValueError): return 0
    cid   = _cid("channel_id")
    chans = {"smp": cid, "mirror": _cid("mirror_channel_id"), "cmp": _cid("cmp_channel_id")}
    chan_key = {v: k for k, v in chans.items() if v}
    chat_cid = _cid("chat_channel_id")
    pfx   = dcfg.get("command_prefix","!")
    bc    = _cfg["bot_control"]

    if not token or not cid:
        write_log("Discord: bot_token or channel_id not set.", "red", "DISCORD"); return

    intents = discord.Intents.default()
    intents.message_content = True
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        global _discord_send_fn
        loop = _aio.get_running_loop()
        async def _send(m, key, chat):
            if chat and chat_cid:
                target, m = chat_cid, f"`[{_SERVER_NAMES[key]}]` {m}"
            else:
                target = chans.get(key) or 0
            ch=bot.get_channel(target)
            if ch: await ch.send(m, allowed_mentions=discord.AllowedMentions.none())
        _discord_send_fn = lambda m, key="smp", chat=False: _aio.run_coroutine_threadsafe(_send(m, key, chat), loop)
        write_log(f"Discord bot ready: {bot.user}", "green", "DISCORD")
        ch=bot.get_channel(cid)
        if ch: await ch.send(f"✅ **mortups v{_VERSION}** online.")

    @bot.event
    async def on_message(message):
        key     = chan_key.get(message.channel.id)
        is_chat = bool(chat_cid) and message.channel.id == chat_cid
        if message.author.bot or not (key or is_chat): return
        content = message.content.strip()
        if not content.startswith(pfx) or is_chat:
            # Chat bridge: shared chat -> every server; own channel -> that server
            if content and _cfg["bridge"].get("enabled", True) and (is_chat or not chat_cid):
                targets = [k for k in ("smp",) + _SIDES
                           if (k == "smp" or _cfg[k].get("enabled", False)) and _server_up(k)] \
                          if is_chat else [key]
                text = f"<{message.author.display_name}> {content[:200]}"
                for t in targets:
                    if _server_up(t):
                        await _aio.get_running_loop().run_in_executor(None, _tellraw, t, "Discord", "blue", text)
            return
        if key in _SIDES:
            await _side_command(message, key, content[len(pfx):])
            return

        parts = content[len(pfx):].split(None,1)
        cmd   = parts[0].lower() if parts else ""
        arg   = parts[1].strip() if len(parts)>1 else ""
        author= message.author.display_name
        loop  = _aio.get_running_loop()
        async def reply(t): await message.channel.send(t)

        if cmd=="help":
            await reply(_discord_help())

        elif cmd=="status":
            r=await loop.run_in_executor(None,invoke_rcon,"list")
            alive=_st.proc is not None and _st.proc.poll() is None
            if r: await reply(f"✅ **Online** (PID `{_st.proc.pid if _st.proc else '?'}`)\n```{r}```")
            elif alive: await reply(f"⚠️ **Starting** (PID `{_st.proc.pid}`) — RCON not ready.")
            else: await reply("❌ **Offline**")

        elif cmd=="say":
            if not arg: await reply("Usage: `!say <message>`")
            else:
                await loop.run_in_executor(None,invoke_rcon,f"say [Discord/{author}] {arg}")
                await reply(f"✅ Sent: *{arg}*")

        elif cmd=="start":
            if _st.proc and _st.proc.poll() is None: await reply("⚠️ Already running.")
            else: _dcmd_queue.put(("start",author)); await reply("⏳ Start queued...")

        elif cmd=="stop":
            if not(_st.proc and _st.proc.poll() is None): await reply("⚠️ Not running.")
            elif dcfg.get("stop_with_backup",True):
                _dcmd_queue.put(("stop_backup",author)); await reply("⏳ Backup + stop queued...")
            else:
                _st.intentional_stop=True
                await loop.run_in_executor(None,invoke_rcon,"stop"); await reply("✅ Stop sent.")

        elif cmd=="restart":
            if not(_st.proc and _st.proc.poll() is None): await reply("⚠️ Not running.")
            else: _dcmd_queue.put(("restart",author)); await reply("⏳ Restart queued...")

        elif cmd=="backup":
            if not _cfg["backups"].get("enabled",True): await reply("❌ Backups are disabled."); return
            if _backup_lock.locked(): await reply("⏳ A backup is already running — I'll do this one right after.")
            else: await reply("⏳ Backup started...")
            fname=await loop.run_in_executor(None,new_backup,"manual",arg)
            f=BACKUP_DIR/fname
            await reply(f"✅ Backup done: `{fname}` ({f.stat().st_size/1_048_576:.1f} MB)" if f.is_file()
                        else "❌ Backup failed. Check the console.")

        elif cmd=="backups":
            bl=backup_list()
            if not bl: await reply("No backups yet."); return
            now=time.time(); lim=_cfg["backups"].get("max_shown_in_chat",6)
            rows=[f"`{b.name}` — {(now-b.stat().st_mtime)/3600:.1f} h ago, {b.stat().st_size/1_048_576:.1f} MB" for b in bl[:lim]]
            more=f"\n… and {len(bl)-lim} more." if len(bl)>lim else ""
            await reply("**Backups (newest first):**\n"+"\n".join(rows)+more+f"\nRestore: `{pfx}restore <file>`")

        elif cmd=="restore":
            parts2=arg.split(); fname=parts2[0] if parts2 else ""
            if not fname: await reply(f"Usage: `{pfx}restore <file.7z>` — see `{pfx}backups`."); return
            if not(_st.proc and _st.proc.poll() is None): await reply("⚠️ The SMP is not running."); return
            if not (Path(fname).name==fname and (BACKUP_DIR/fname).is_file()):
                await reply(f"❌ Not found: `{fname}` — see `{pfx}backups`."); return
            confirmed = len(parts2)>1 and parts2[1].lower()=="confirm"
            if not confirmed or time.time()-_restore_pending.pop((message.channel.id,fname),0)>60:
                _restore_pending[(message.channel.id,fname)]=time.time()
                await reply(f"⚠️ **Restore** puts the SMP back to `{fname}`: **everything since that backup is lost** "
                            f"(a safety copy of the current world is made first).\n"
                            f"To go ahead, type `{pfx}restore {fname} confirm` within 60 s."); return
            _dcmd_queue.put((f"restore:{fname}",author))
            await reply(f"⏳ Restoring `{fname}` — the SMP restarts in a moment...")

        elif cmd=="test":
            pid  =_st.proc.pid if _st.proc else "none"
            alive=_st.proc is not None and _st.proc.poll() is None
            await reply(
                f"🔧 **mortups v{_VERSION}**\n"
                f"Platform  : `{_PLAT}`\n"
                f"Config    : `{_active_cfg.name}`\n"
                f"Channel   : `{cid}` {'✅' if message.channel.id==cid else '❌ WRONG'}\n"
                f"Server    : PID `{pid}`  alive:`{alive}`\n"
                f"Login     : `{'on' if _cfg['login']['enabled'] else 'off'}`\n"
                f"Crash rst : `{'on' if _cfg['crash_restart']['enabled'] else 'off'}` "
                f"count:`{_crash_count}`\n"
                f"Mirror    : `{'on' if _cfg['mirror']['enabled'] else 'off'}`\n"
                f"BungeeCord: `{_bungee.status()}`\n"
                f"PCRC      : `{_pcrc.status()}`\n"
                f"Bots      : `{sorted(_spawned_bots) or 'none'}`"
            )

        elif cmd=="bungee":
            bc2=_cfg["bungeecord"]
            if not bc2.get("enabled",False):
                await reply("❌ BungeeCord disabled (bungeecord.enabled in config)."); return
            sub=arg.strip().lower()
            if sub=="start":   r=await loop.run_in_executor(None,_bungee.start); await reply(f"🔀 {r}")
            elif sub=="stop":  r=await loop.run_in_executor(None,_bungee.stop);  await reply(f"⏹️ {r}")
            elif sub=="status": await reply(f"🔀 {_bungee.status()}")
            else: await reply("Usage: `!bungee start / stop / status`")

        elif cmd=="replay":
            if not _cfg["pcrc"]["enabled"]:
                await reply("❌ PCRC disabled (pcrc.enabled in config)."); return
            sub=arg.strip().lower()
            if sub=="start":   r=await loop.run_in_executor(None,_pcrc.start); await reply(f"🎥 {r}")
            elif sub=="stop":  r=await loop.run_in_executor(None,_pcrc.stop);  await reply(f"⏹️ {r}")
            elif sub=="status": await reply(f"🎥 {_pcrc.status()}")
            else: await reply("Usage: `!replay start / stop / status`")

        elif cmd=="mirror":
            if not _cfg["mirror"]["enabled"]:
                await reply("❌ Mirror disabled (mirror.enabled in config)."); return
            sub=arg.strip().lower()
            if sub=="status": r=await loop.run_in_executor(None,mirror_status); await reply(f"🪞 {r}")
            elif sub.split()[:1]==["sync"]:
                warn=_sync_needs_confirm(message.channel.id, sub=="sync confirm", pfx)
                if warn: await reply(warn); return
                await reply("⏳ Syncing world files...")
                r=await loop.run_in_executor(None,mirror_sync_world); await reply(f"🪞 {r}")
            elif sub=="start": r=await loop.run_in_executor(None,mirror_start); await reply(f"▶️ {r}")
            elif sub=="stop":  r=await loop.run_in_executor(None,mirror_stop);  await reply(f"⏹️ {r}")
            else:
                addr=_cfg["mirror"].get("public_address","not configured")
                ms=await loop.run_in_executor(None,mirror_status)
                await reply(f"🪞 **Mirror**: `{addr}`\n{ms}\n`!mirror status/sync/start/stop`")

        elif cmd=="cmp":
            if not _cfg["cmp"]["enabled"]:
                await reply("❌ CMP disabled (cmp.enabled in config)."); return
            sub=arg.strip().lower()
            if sub=="start":  r=await loop.run_in_executor(None,side_start,"cmp"); await reply(f"▶️ {r}")
            elif sub=="stop": r=await loop.run_in_executor(None,side_stop,"cmp");  await reply(f"⏹️ {r}")
            else:
                addr=_cfg["cmp"].get("public_address","not configured")
                r=await loop.run_in_executor(None,side_status,"cmp")
                await reply(f"🧪 **CMP**: `{addr}`\n{r}\n`!cmp status/start/stop`")

        elif cmd=="bot":
            if not bc.get("enabled",False):
                await reply("❌ Bot control disabled."); return
            sub_parts=arg.split(None,2); sub=sub_parts[0].lower() if sub_parts else ""
            if sub=="list":
                await reply("Active: "+(("`"+"`,`".join(sorted(_spawned_bots))+"`") if _spawned_bots else "none"))
            elif sub in("spawn","kill") and len(sub_parts)>=2:
                bname=sub_parts[1]
                r=await loop.run_in_executor(None,invoke_rcon,f"player {bname} {sub}")
                if sub=="spawn": _spawned_bots.add(bname)
                else: _spawned_bots.discard(bname)
                await reply(f"✅ {sub.capitalize()} `{bname}`."+(f"\n```{r}```" if r else ""))
            elif sub=="action" and len(sub_parts)>=3:
                bname=sub_parts[1]; action=sub_parts[2].lower()
                allowed=[a.lower() for a in bc["allowed_actions"]]
                if action not in allowed:
                    await reply(f"❌ Not allowed: `{action}`")
                else:
                    r=await loop.run_in_executor(None,invoke_rcon,f"player {bname} {action}")
                    await reply(f"✅ `{bname}` → `{action}`"+(f"\n```{r}```" if r else ""))
            else:
                await reply("Usage: `!bot list / spawn <n> / kill <n> / action <n> <a>`")

    async def _side_command(message, key: str, text: str) -> None:
        """!help !status !start !stop !say (and !sync for the mirror) in that server's channel."""
        parts = text.split(None, 1)
        cmd   = parts[0].lower() if parts else ""
        arg   = parts[1].strip() if len(parts) > 1 else ""
        label = _SERVER_NAMES[key]
        loop  = _aio.get_running_loop()
        async def reply(t): await message.channel.send(t, allowed_mentions=discord.AllowedMentions.none())
        if not _cfg[key].get("enabled", False):
            await reply(f"❌ {label} disabled ({key}.enabled in config)."); return
        if cmd == "status":   # same look as !status in the SMP channel
            r = await loop.run_in_executor(None, side_rcon, key, "list")
            proc = _side_procs.get(key)
            pid = f" (PID `{proc.pid}`)" if proc and proc.poll() is None else ""
            if r: await reply(f"✅ **{label} online**{pid}\n```{r}```")
            elif pid: await reply(f"⚠️ **{label} starting**{pid} — RCON not ready.")
            else: await reply(f"❌ **{label} offline**")
        elif cmd == "start": await reply("▶️ " + await loop.run_in_executor(None, side_start, key))
        elif cmd == "stop":  await reply("⏹️ " + await loop.run_in_executor(None, side_stop, key))
        elif cmd == "say" and arg:
            await loop.run_in_executor(None, _tellraw, key, "Discord", "blue",
                                       f"<{message.author.display_name}> {arg[:200]}")
            await reply("✅ Sent.")
        elif cmd == "sync" and key == "mirror":
            warn = _sync_needs_confirm(message.channel.id, arg.lower() == "confirm", pfx)
            if warn: await reply(warn); return
            await reply("⏳ Copying the SMP world to the mirror...")
            await reply("🪞 " + await loop.run_in_executor(None, mirror_sync_world))
        else:
            await reply(f"**{label} commands:** `{pfx}status` `{pfx}start` `{pfx}stop` `{pfx}say <msg>`"
                        + (f" `{pfx}sync`" if key == "mirror" else ""))

    def _run():
        try: bot.run(token, log_handler=None)
        except Exception as e: write_log(f"Discord bot error: {e}", "red", "DISCORD")

    threading.Thread(target=_run, name="discord-bot", daemon=True).start()
    write_log("Discord bot thread started.", "blue", "DISCORD")


def _handle_dcmd(proc: subprocess.Popen) -> None:
    try: cmd,author=_dcmd_queue.get_nowait()
    except _queue_mod.Empty: return
    write_log(f"Discord '{cmd}' from {author}.", "blue", "DISCORD")
    if cmd=="stop_backup":
        discord_send("⏳ Creating backup before stop...")
        new_backup("manual","discord-prestop")
        discord_send("✅ Backup done. Stopping...")
        _st.intentional_stop=True; invoke_rcon("stop")
    elif cmd=="restart":
        _st.discord_restart=_st.intentional_stop=True
        discord_send("🔄 Stopping for restart..."); invoke_rcon("stop")
    elif cmd=="start":
        discord_send("⚠️ Already running.")
    elif cmd.startswith("restore:"):
        fname=cmd.split(":",1)[1]
        if invoke_restore(fname, proc):
            _st.discord_restart=True   # main loop restarts the SMP after it exits
            discord_send(f"✅ Restore complete: `{fname}`. Starting the SMP...")
        else:
            discord_send(f"❌ Restore of `{fname}` cancelled (backup running or file invalid).")


# ─────────────────────────────────────────────────────────────────────────────
#  SIGNAL HANDLER
# ─────────────────────────────────────────────────────────────────────────────

def _on_signal(signum, frame):
    print(); write_log("Manager interrupted.", "yellow", "SERVER")
    if _st.proc and _st.proc.poll() is None:
        write_log(f"Server still running (PID {_st.proc.pid}).", "yellow", "SERVER")
    sys.exit(0)

signal.signal(signal.SIGINT, _on_signal)
if hasattr(signal,"SIGTERM"): signal.signal(signal.SIGTERM, _on_signal)


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    global _crash_count, SEVEN_ZIP

    os.system("cls" if IS_WINDOWS else "clear")

    W=58; border=f"  +{'-'*W}+"
    def row(t): print(f"  |{t:<{W}.{W}}|")

    cr=_cfg["crash_restart"]; dc=_cfg["discord"]; bc=_cfg["bot_control"]
    mr=_cfg["mirror"];        pc=_cfg["pcrc"];    lg=_cfg["login"]
    bk=_cfg["backups"];       bu=_cfg["bungeecord"]

    print(); print(border)
    row(f"             mortups  v{_VERSION}  by mortamc  ·  {_PLAT}            ")
    print(border)
    row(f"  Config    : {_active_cfg.name}")
    row(f"  RAM       : {_sc['min_ram_gb']}–{_sc['max_ram_gb']} GB")
    row(f"  Backup    : {'every '+str(bk['interval_min'])+'min  keep '+str(bk['retention_days'])+'d' if bk.get('enabled',True) else 'DISABLED'}")
    row(f"  Login     : {'enabled' if lg['enabled'] else 'disabled'}")
    row(f"  Crash rst : {'enabled  max='+str(cr['max_retries']) if cr['enabled'] else 'disabled'}")
    row(f"  Mirror    : {'enabled' if mr['enabled'] else 'disabled'}")
    row(f"  CMP       : {'enabled (superflat creative)' if _cfg['cmp']['enabled'] else 'disabled'}")
    row(f"  Bridge    : {'on' if _cfg['bridge']['enabled'] else 'off'}{'  + in-game' if _cfg['bridge']['enabled'] and _cfg['bridge']['ingame'] else ''}")
    row(f"  BungeeCord: {'enabled' if bu['enabled'] else 'disabled'}")
    row(f"  Hibernate : {'after '+str(_cfg['hibernate']['idle_min'])+' min empty' if _cfg['hibernate']['enabled'] else 'disabled'}")
    row(f"  Discord   : {'enabled' if dc['enabled'] else 'disabled'}")
    row(f"  Bot ctrl  : {'enabled (Carpet)' if bc['enabled'] else 'disabled'}")
    row(f"  PCRC      : {'enabled' if pc['enabled'] else 'disabled'}")
    print(border); print()

    # ── Pre-flight checks ─────────────────────────────────────────────────────

    jar = _prepare_server(SERVER_DIR, _sc["jar"], _sc.get("carpet", False), "Main server")
    if not jar:
        write_log("Main server is not ready — nothing was started.", "red","ERROR")
        sys.exit(1)
    JAVA_ARGS[JAVA_ARGS.index("-jar")+1] = jar

    for key in _SIDES:
        if _cfg[key].get("enabled",False) and _side_dir(key) and not _setup_side(key):
            write_log(f"{_SERVER_NAMES[key]} disabled for this session.", "yellow","SETUP")
            _cfg[key]["enabled"] = False

    if not SEVEN_ZIP:
        found=_auto_install_7zip()
        if found:
            SEVEN_ZIP=found
        else:
            write_log("7-Zip not found.", "red","ERROR")
            write_log(
                "sudo apt install p7zip-full" if IS_LINUX
                else "brew install p7zip" if IS_MACOS
                else "https://7-zip.org",
                "yellow","ERROR"
            )
            sys.exit(1)

    write_log(f"Platform  : {_PLAT}",   "darkgray","INFO")
    write_log(f"7-Zip     : {SEVEN_ZIP}", "darkgray","INFO")
    write_log(f"Backups   : {BACKUP_DIR}","darkgray","INFO")
    write_log(f"Log       : {LOG_FILE}",  "darkgray","INFO")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    try: os.chdir(SERVER_DIR)
    except Exception as e:
        write_log(f"Cannot cd to server dir: {e}","red","ERROR"); sys.exit(1)

    # Auto-set gamemode=3 when login is enabled
    if lg["enabled"]:
        _ensure_gamemode3()
        write_log("[NOTICE] Login uses /trigger: players register with a numeric PIN "
                  "(/trigger register set 1234).", "yellow", "LOGIN")

    # Auto-download optional tools
    if pc.get("enabled",False) and not pc.get("pyz_path",""):
        _auto_download_pcrc()
    if bu.get("enabled",False):
        _auto_download_bungee()
        result = _bungee.start()
        write_log(f"BungeeCord: {result}", "blue","BUNGEE")

    _start_discord_bot()

    for key in _SIDES:
        if _cfg[key].get("enabled",False) and _cfg[key].get("auto_start",True) and _side_dir(key):
            write_log(f"{_SERVER_NAMES[key]}: {side_start(key)}", "blue","MIRROR")

    # Mirror world sync schedule
    sync_min = mr.get("world_sync_interval_min",0)
    next_mirror_sync = (
        time.time() + sync_min*60
        if mr.get("enabled",False) and mr.get("world_sync_enabled",False) and sync_min>0
        else 0.0
    )

    # Poll interval: 0.5 s when login is enabled (rapid tp-back), 10 s otherwise
    poll_sec = 0.5 if _cfg.get("login",{}).get("enabled") else (2 if _cfg["bridge"]["enabled"] else 10)

    if sys.stdin and sys.stdin.isatty():
        threading.Thread(target=_forward_keyboard, daemon=True, name="keyboard").start()

    keep_running          = True
    restart_after_restore = False

    while keep_running:

        write_log(f"Starting Minecraft server ({_sc['max_ram_gb']} GB RAM)...","green","SERVER")
        write_log(f"Command: {_sc['java_exe']} {' '.join(JAVA_ARGS)}","darkgray","SERVER")

        server_start   = time.time()
        proc           = subprocess.Popen([_sc["java_exe"]]+JAVA_ARGS, cwd=str(SERVER_DIR), stdin=subprocess.PIPE)
        _st.proc       = proc
        _st.discord_restart = _st.intentional_stop = False

        time.sleep(1)
        if proc.poll() is not None:
            write_log("Server process failed to start.","red","ERROR")
            discord_send("❌ Server failed to start."); keep_running=False; continue

        write_log(f"Server started (PID {proc.pid}). Waiting {_sc['startup_wait_sec']}s...","green","SERVER")
        discord_send(f"▶️ **Server started** (PID `{proc.pid}`) — loading world...")
        for _ in range(int(_sc["startup_wait_sec"])):
            if proc.poll() is not None: break
            time.sleep(1)

        if bk.get("enabled",True) and bk.get("on_start",False) and not restart_after_restore:
            backup_async("startup")

        next_backup = (
            time.time() + bk["interval_min"]*60
            if bk.get("enabled",True) else float("inf")
        )
        if bk.get("enabled",True):
            write_log(f"Next backup: {datetime.fromtimestamp(next_backup):%H:%M}","cyan","SERVER")

        log_pos               = 0   # Minecraft starts a fresh latest.log on every launch
        restart_after_restore = False
        _pending_login.clear()
        _pending_pos.clear()
        if lg["enabled"]: _login_setup()
        _restore_online_pending()

        server_was_stable = False
        hb               = _cfg["hibernate"]
        next_idle_check  = time.time() + 60
        empty_since: Optional[float] = None
        _st.hibernating  = False
        stable_at         = server_start + cr["stable_after_min"]*60

        # ── Inner loop ────────────────────────────────────────────────────────

        while proc.poll() is None:

            time.sleep(poll_sec)

            # Automatic backup
            if bk.get("enabled",True) and time.time()>=next_backup:
                backup_async("auto")
                next_backup=time.time()+bk["interval_min"]*60
                write_log(f"Next backup: {datetime.fromtimestamp(next_backup):%H:%M}","darkgray","SERVER")

            # Crash counter stability reset
            if cr["enabled"] and not server_was_stable and time.time()>=stable_at:
                server_was_stable=True
                if _crash_count>0:
                    _crash_count=0
                    write_log("Server stable — crash counter reset.","darkgray","CRASH")

            # Automatic mirror world sync
            if next_mirror_sync>0 and time.time()>=next_mirror_sync:
                write_log("Scheduled mirror world sync...","cyan","MIRROR")
                threading.Thread(target=mirror_sync_world,daemon=True).start()
                next_mirror_sync=time.time()+sync_min*60

            # Hibernate when nobody is online for idle_min
            if hb["enabled"] and time.time() >= next_idle_check and not _st.intentional_stop:
                next_idle_check = time.time() + 60
                m_ = re.search(r"There are (\d+)", invoke_rcon("list") or "")
                if m_ and m_.group(1) == "0":
                    empty_since = empty_since or time.time()
                    if time.time() - empty_since >= hb["idle_min"] * 60:
                        write_log(f"Nobody online for {hb['idle_min']} min — hibernating.", "cyan", "HIBERNATE")
                        discord_send("💤 **Hibernating** — join the server or use `!start` to wake it up.")
                        _st.hibernating = _st.intentional_stop = True
                        server_console("save-all"); invoke_rcon("stop")
                else:
                    empty_since = None

            # Read new log lines
            cmds,joins,leaves,auth_events,chat_lines,graceful_stop,log_pos = read_log(log_pos)

            # Real-time graceful stop detection (crash restart fix)
            if graceful_stop and not _st.intentional_stop:
                _st.intentional_stop=True
                write_log("Graceful stop detected in log.","darkgray","SERVER")

            # Chat bridge: SMP -> mirror/CMP/Discord, and mirror/CMP -> the rest
            bridge_out("smp", chat_lines, joins, leaves)
            bridge_poll_sides()

            # Auth events (login system)
            process_auth_events(joins,leaves,auth_events,log_pos)
            refresh_login_effects()

            # In-game command dispatcher
            for player, cmd, arg in cmds:
                write_log(f"In-game: '{player}' {cmd} {arg}","magenta","CMD")

                # Block commands from unauthenticated players
                if lg["enabled"] and player.lower() in _pending_login:
                    _bar(player,"Authenticate first: /trigger login set <PIN>","red")
                    continue

                enabled, allowed = cmd_allowed(player, cmd.lstrip("!"))
                if not enabled:
                    invoke_rcon(f"say {S}c[Manager] {S}f{player}{S}c: command is disabled.")
                    continue
                if not allowed:
                    invoke_rcon(f"say {S}c[Manager] {S}f{player}{S}c: no permission.")
                    continue

                # ── !help ─────────────────────────────────────────────────────
                if cmd=="!help":
                    _ingame_help(player)

                # ── !save ─────────────────────────────────────────────────────
                elif cmd=="!save":
                    invoke_rcon(f"say {S}e[Save] {S}fSaving world...")
                    server_console("save-all")
                    invoke_rcon(f"say {S}a[Save] {S}fWorld saved.")

                # ── !backup [name] ────────────────────────────────────────────
                elif cmd=="!backup":
                    if not bk.get("enabled",True):
                        invoke_rcon(f"say {S}c[Manager] {S}fBackups are disabled.")
                    else:
                        write_log(f"'{player}' backup"+(f": '{arg}'" if arg else "."), "cyan","CMD")
                        backup_async("manual",arg)

                # ── !backups ──────────────────────────────────────────────────
                elif cmd=="!backups":
                    if not bk.get("enabled",True):
                        invoke_rcon(f"say {S}c[Manager] {S}fBackups are disabled.")
                    else:
                        bl  = backup_list()
                        lim = bk.get("max_shown_in_chat",6)
                        if not bl:
                            invoke_rcon(f"say {S}e[Backups] {S}fNo backups yet.")
                        else:
                            invoke_rcon(f"say {S}e[{S}6Backups{S}e] {S}fAvailable (newest first):")
                            now=time.time()
                            for bf in bl[:lim]:
                                h  = round((now-bf.stat().st_mtime)/3600,1)
                                mb = round(bf.stat().st_size/1_048_576,1)
                                ac = f"{S}a" if int(h)<2 else f"{S}e" if int(h)<48 else f"{S}c"
                                invoke_rcon(f"say {S}7 - {S}f{bf.name} {ac}({h}h ago{S}7, {mb} MB)")
                            if len(bl)>lim:
                                invoke_rcon(f"say {S}7   ... and {len(bl)-lim} more.")
                            invoke_rcon(f"say {S}e[Backups] {S}fRestore: {S}b!restore {S}f<filename.7z>")

                # ── !restore <filename> ───────────────────────────────────────
                elif cmd=="!restore":
                    if not bk.get("enabled",True):
                        invoke_rcon(f"say {S}c[Manager] {S}fBackups are disabled.")
                    elif not arg:
                        invoke_rcon(f"say {S}c[Restore] {S}fUsage: {S}e!restore filename.7z")
                        invoke_rcon(f"say {S}c[Restore] {S}fType {S}e!backups {S}fto list files.")
                    else:
                        write_log(f"'{player}' restore: {arg}","yellow","CMD")
                        if invoke_restore(arg,proc): restart_after_restore=True

                # ── !server ───────────────────────────────────────────────────
                elif cmd=="!server":
                    if bu.get("enabled",False) and _bungee.is_alive():
                        ok=_bungee.transfer(player,"main")
                        if not ok:
                            invoke_rcon(f"say {S}c[Manager] {S}fTransfer failed.")
                    else:
                        addr=_sc.get("public_address","not configured")
                        invoke_rcon(f"say {S}6[Server] {S}fMain server: {S}e{addr}")
                        if not bu.get("enabled",False):
                            invoke_rcon(f"kick {player} Connect to main server: {addr}")

                # ── !mirror ───────────────────────────────────────────────────
                elif cmd=="!mirror":
                    if not mr.get("enabled",False):
                        invoke_rcon(f"say {S}c[Manager] {S}fMirror is not enabled.")
                    elif bu.get("enabled",False) and _bungee.is_alive():
                        ok=_bungee.transfer(player,"mirror")
                        if not ok:
                            invoke_rcon(f"say {S}c[Manager] {S}fTransfer failed.")
                    else:
                        addr=mr.get("public_address","not configured")
                        invoke_rcon(f"say {S}6[Mirror] {S}fMirror server: {S}e{addr}")
                        invoke_rcon(f"kick {player} Connect to mirror server: {addr}")

                # ── !calc <expression> ────────────────────────────────────────
                elif cmd=="!calc":
                    if not _cfg["calculator"].get("enabled",True):
                        invoke_rcon(f"say {S}c[Manager] {S}fCalculator is disabled.")
                    elif not arg:
                        invoke_rcon(f"tell {player} {S}cUsage: {S}e!calc <expression>")
                        invoke_rcon(f"tell {player} {S}7Example: !calc 2^10 * 1.5")
                    else:
                        result=_safe_calc(arg)
                        if _cfg["calculator"].get("private",True):
                            invoke_rcon(f"tell {player} {S}6{arg} {S}f= {S}e{result}")
                        else:
                            invoke_rcon(f"say {S}6{player}: {S}f{arg} {S}7= {S}e{result}")
                        write_log(f"'{player}' calc: {arg} = {result}","cyan","CALC")

                # ── !seed ─────────────────────────────────────────────────────
                elif cmd=="!seed":
                    if not _cfg["seed"].get("enabled",True):
                        invoke_rcon(f"say {S}c[Manager] {S}f!seed is disabled.")
                    else:
                        raw=invoke_rcon("seed")
                        # Extract just the number from "Seed: [123456789]"
                        m2=re.search(r"-?\d+", raw) if raw else None
                        seed_val=m2.group() if m2 else (raw or "unavailable")
                        invoke_rcon(f"tell {player} {S}6World seed: {S}e{seed_val}")
                        write_log(f"'{player}' requested seed: {seed_val}","cyan","SEED")

                # ── !replay start/stop/status ─────────────────────────────────
                elif cmd=="!replay":
                    if not _cfg["pcrc"].get("enabled",False):
                        invoke_rcon(f"say {S}c[Manager] {S}fPCRC is disabled.")
                    else:
                        sub=arg.strip().lower()
                        if sub=="start":
                            r=_pcrc.start()
                            invoke_rcon(f"say {S}6[PCRC] {S}f{r}")
                        elif sub=="stop":
                            r=_pcrc.stop()
                            invoke_rcon(f"say {S}6[PCRC] {S}f{r}")
                        elif sub=="status":
                            invoke_rcon(f"say {S}6[PCRC] {S}f{_pcrc.status()}")
                        else:
                            invoke_rcon(f"tell {player} {S}cUsage: {S}e!replay start/stop/status")

            _handle_dcmd(proc)

        # ── Post-exit decision ─────────────────────────────────────────────────

        *_, graceful_stop, log_pos = read_log(log_pos)
        if graceful_stop: _st.intentional_stop = True
        exit_code=proc.returncode
        write_log(f"Server exited (code {exit_code}).","yellow","SERVER")

        if restart_after_restore:
            write_log("Restarting after restore in 5s...","yellow","SERVER")
            discord_send("🔄 **Restore complete.** Restarting in 5s...")
            time.sleep(5)

        elif _st.discord_restart:
            write_log("Restarting after Discord request in 5s...","yellow","SERVER")
            discord_send("🔄 **Restarting** in 5s...")
            time.sleep(5)

        elif _st.hibernating:
            if not _hibernate_wait(): keep_running = False
            else: discord_send("☀️ **Waking up** from hibernation...")

        elif _st.intentional_stop:
            write_log("Server stopped normally.","yellow","SERVER")
            if dc["enabled"] and dc.get("standby_when_stopped",True):
                write_log("Standby — waiting for Discord !start.","darkgray","SERVER")
                discord_send("⏸️ **Server stopped.** Use `!start` to restart.")
                while True:
                    time.sleep(5)
                    try:
                        dcmd,dauthor=_dcmd_queue.get_nowait()
                        if dcmd in("start","restart"):
                            write_log(f"Discord !start from {dauthor}.","blue","DISCORD")
                            discord_send(f"▶️ Starting (by **{dauthor}**)...")
                            break
                    except _queue_mod.Empty: pass
            else:
                discord_send("🔴 **Server stopped.** Manager shutting down.")
                keep_running=False

        elif cr["enabled"]:
            is_crash=_has_crash_report(server_start)
            _crash_count+=1
            write_log(
                f"Crash detected (exit {exit_code}, report={'yes' if is_crash else 'no'}). "
                f"Attempt {_crash_count}/{cr['max_retries']}.", "red","CRASH"
            )
            discord_send(
                f"💥 **Crashed** (exit `{exit_code}`, "
                f"report:{'yes' if is_crash else 'no'}). "
                f"Attempt **{_crash_count}/{cr['max_retries'] if cr['max_retries']>0 else '∞'}**."
            )
            max_r=cr["max_retries"]
            if max_r>0 and _crash_count>max_r:
                write_log(f"Max crash retries ({max_r}) reached.","red","CRASH")
                discord_send(f"🛑 **Max retries ({max_r}) reached.** Manual intervention required.")
                keep_running=False
            else:
                write_log(f"Restarting in {cr['cooldown_sec']}s...","yellow","CRASH")
                time.sleep(cr["cooldown_sec"])
        else:
            write_log("Server exited unexpectedly. Crash restart is disabled.","yellow","SERVER")
            discord_send("🔴 **Server stopped unexpectedly.**")
            keep_running=False

    for key in _SIDES:
        if side_running(key): write_log(f"{_SERVER_NAMES[key]}: {side_stop(key)}", "blue","MIRROR")
    if bu.get("enabled",False) and _bungee.is_alive(): _bungee.stop()
    if _pcrc.is_alive(): _pcrc.stop()
    print()
    if _backup_lock.locked():
        write_log("Waiting for the running backup to finish...", "yellow","BACKUP")
    with _backup_lock: pass
    write_log("Manager stopped.", "darkgray","INFO")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback; traceback.print_exc()
        write_log("mortups crashed — the error is above. Copy it if you ask for help.", "red", "ERROR")
    finally:
        _pause()
