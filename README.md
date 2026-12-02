# mortups v3.6

Administrador de servidores de **Minecraft 1.12.2** (Windows, Linux y macOS) hecho en Python, por mortamc.
Corre al lado del server: backups automáticos, comandos en el chat, login, Discord, server espejo creativo, Carpet y más.

> **No modifica tu server.** Todo lo que toca archivos del server te avisa y te pregunta antes.
> Carpet se arma en un jar aparte (`server-carpet.jar`) y el espejo vive en su propia carpeta.

## Requisitos

- Python 3.8+ ([python.org](https://python.org), marcá *Add to PATH*)
- Java 8 ([adoptium.net](https://adoptium.net))
- 7-Zip ([7-zip.org](https://7-zip.org)) para los backups

## Uso rápido

1. Copiá `mortups.py` y `start.bat` en la carpeta del server (o en una carpeta vacía: te ofrece bajar el `server.jar` 1.12.2 oficial).
2. Doble clic en `start.bat` (Linux/macOS: `python3 mortups.py`). La primera vez crea `mortups.jsonc` y se pausa.
3. Abrí `mortups.jsonc`: está todo explicado adentro. Lo mínimo es la contraseña de RCON, que tiene que ser la misma que en `server.properties`:
   ```
   enable-rcon=true
   rcon.port=25575
   rcon.password=tuclave
   ```
4. Volvé a abrir `start.bat`. Si falta algo (jar, EULA), te pregunta en la consola.

Si algo falla, la ventana **ya no se cierra sola**: queda el error en pantalla.

## Principal + creativo

En `mortups.jsonc`:

```jsonc
"mirror": { "enabled": true }      // server_dir "creative" por defecto
```

La primera vez, con tu confirmación, crea `creative/` con su jar, `server.properties` (modo creativo, puerto 25567, RCON 25576) y una **copia** del mundo principal. Arranca y se apaga junto con el principal. Para traer cambios del principal: `!mirror sync` en Discord (con `world_sync_enabled: true`).

## Carpet Mod

`"server": { "carpet": true }` → baja el Carpet 1.12.2 de [gnembon/carpetmod112](https://github.com/gnembon/carpetmod112) y arma `server-carpet.jar` a partir del vanilla. Tu `server.jar` queda igual. Si el jar no es vanilla 1.12.2 exacto (Forge, Spigot…), avisa y no aplica Carpet.

## Hibernación

`"hibernate": { "enabled": true, "idle_min": 10 }` → si no hay nadie conectado durante 10 min, guarda y apaga el server.
Mientras duerme, en la lista de servers aparece como *dormido*; el primero que intenta entrar lo despierta (vuelve a conectarse en ~30 s). También se despierta con `!start` en Discord.

## Comandos en el juego

| Comando | Qué hace |
|---|---|
| `!help` | Lista de comandos |
| `!save` | Guarda el mundo |
| `!backup [nombre]` | Backup manual |
| `!backups` | Lista backups |
| `!restore <archivo.7z>` | Restaura y reinicia (solo ops por defecto) |
| `!server` / `!mirror` | Ir al principal / al creativo (con BungeeCord te pasa directo) |
| `!calc <cuenta>` | Calculadora |
| `!seed` | Semilla (solo la ves vos) |
| `!replay start/stop/status` | Grabación con PCRC |
| `/trigger register set <PIN>` · `/trigger login set <PIN>` | Login (PIN numérico, nadie más lo ve) |

Discord: `!status !say !start !stop !restart !mirror … !bot … !bungee … !replay …` (ver `!help`).

## Funciones (todas se prenden en `mortups.jsonc`)

Backups automáticos con retención · permisos por comando · login con PIN · hibernación · reinicio tras crash · bot de Discord · BungeeCord · server espejo · PCRC (replays) · bots de Carpet.

## Licencia

MIT
