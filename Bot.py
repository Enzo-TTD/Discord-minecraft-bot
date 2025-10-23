import os
import asyncio
import socket
import time
from contextlib import closing
from dotenv import load_dotenv

import discord
from discord.ext import commands

import aiomcrcon

from mcstatus import JavaServer

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "YOUR_DISCORD_TOKEN")
BOT_PREFIX = os.getenv("BOT_PREFIX", "!")
MINECRAFT_HOST = os.getenv("MINECRAFT_HOST", "127.0.0.1")
MINECRAFT_PORT = int(os.getenv("MINECRAFT_PORT", 25565))
RCON_HOST = os.getenv("RCON_HOST", MINECRAFT_HOST)
RCON_PORT = int(os.getenv("RCON_PORT", 25575))
RCON_PASSWORD = os.getenv("RCON_PASSWORD", "")

BROADCAST_PERMISSION = "manage_guild" 

intents = discord.Intents.default()
intents.message_content = True 

bot = commands.Bot(command_prefix=BOT_PREFIX, intents=intents, help_command=None)


# ---------- utilities ----------
async def tcp_ping(host: str, port: int, timeout: float = 5.0) -> (bool, float): # type: ignore
    """Return (is_open, latency_seconds). Simple TCP connect to check port."""
    start = time.time()
    try:
        fut = asyncio.get_event_loop().run_in_executor(
            None, lambda: socket.create_connection((host, port), timeout)
        )
        conn = await asyncio.wait_for(fut, timeout=timeout + 0.2)
        conn.close()
        latency = time.time() - start
        return True, latency
    except Exception:
        return False, 0.0


async def rcon_send(cmd: str, timeout: int = 3) -> str:
    """Connect via RCON, send a command, return response string."""
    if not RCON_PASSWORD:
        raise RuntimeError("RCON password not configured.")
    client = aiomcrcon.Client(RCON_HOST, RCON_PORT, RCON_PASSWORD)
    try:
        await client.connect(timeout=timeout)
        response_tuple = await client.send_cmd(cmd, timeout=timeout)
        await client.close()
        return response_tuple[0]
    except Exception as e:
        try:
            await client.close()
        except Exception:
            pass
        raise


def parse_list_response(text: str) -> list:
    """
    Parses the response from the 'list' command to extract player names.
    Handles responses like:
    - "There are 2 of 20 players online: player1, player2"
    - "There are 0 of 20 players online:"
    """
    try:
        # The player list comes after the colon
        parts = text.split(":")
        if len(parts) > 1:
            players_str = parts[1].strip()
            if players_str:
                # Split by comma and filter out any empty strings
                return [p.strip() for p in players_str.split(",") if p.strip()]
    except Exception as e:
        print(f"Error parsing list response: {e}")
    
    return []



# ---------- commands ----------
@bot.command(name="status", help="Check if the Minecraft server is online (local & external if configured).")
async def mcstatus(ctx):
    # Local/internal check
    online_local, latency_local = await tcp_ping(MINECRAFT_HOST, MINECRAFT_PORT)
    local_status = f"✅ **Local/Internal**: {'Online' if online_local else 'Offline'}"
    if online_local:
        local_status += f" (TCP {MINECRAFT_PORT} open, ~{round(latency_local*1000)} ms)"
    
    # Optional external/public check
    external_host = os.getenv("MINECRAFT_PUBLIC_HOST")
    if external_host:
        online_ext, latency_ext = await tcp_ping(external_host, MINECRAFT_PORT)
        external_status = f"🌐 **External/Public** ({external_host}): {'Online' if online_ext else 'Offline'}"
        if online_ext:
            external_status += f" (TCP {MINECRAFT_PORT} open, ~{round(latency_ext*1000)} ms)"
    else:
        external_status = "🌐 **External/Public**: Not configured. Set MINECRAFT_PUBLIC_HOST in .env to check."
    
    await ctx.send(f"{local_status}\n{external_status}")


@bot.command(name="players", help="List online players. Uses RCON if configured, otherwise a best-effort status.")
async def mcplayers(ctx):
    # Try RCON first
    if RCON_PASSWORD:
        try:
            resp = await rcon_send("list")
            players = parse_list_response(resp)
            if players:
                await ctx.send(f"Players online ({len(players)}): {', '.join(players)}")
            else:
                await ctx.send("No players online right now.")
            return
        except Exception as e:
            print("RCON error (mcplayers):", e)

    # Fallback: mcstatus
    try:
        srv = JavaServer(MINECRAFT_HOST, MINECRAFT_PORT)
        status = srv.status()
        players = getattr(status, "players", None)
        sample = getattr(players, "sample", None)
        if sample:
            names = [p.name for p in sample if hasattr(p, "name")]
            await ctx.send(f"Players online (sample): {', '.join(names)}")
        else:
            # if sample empty, show count at least
            count = getattr(players, "online", None) or getattr(players, "max", None)
            await ctx.send(f"Players online: {getattr(players,'online', 'unknown')} (no names available from ping).")
    except Exception as e:
        await ctx.send("Couldn't fetch player list (RCON not available / server unresponsive).")


@bot.command(name="say", help="Send a message to everyone on the Minecraft server (requires RCON).")
@commands.has_guild_permissions(manage_guild=True)
async def mcbroadcast(ctx, *, message: str):
    if not RCON_PASSWORD:
        await ctx.send("RCON not configured on the bot. Set RCON_PASSWORD env var or configure in the script.")
        return

    json_tellraw = False

    try:
        if json_tellraw:
            tellraw_cmd = f'tellraw @a {{"text":"[Discord] {ctx.author.display_name}: {message}"}}'
            resp = await rcon_send(tellraw_cmd)
        else:
            cmd = f'say [Discord] {ctx.author.display_name}: {message}'
            resp = await rcon_send(cmd)

        await ctx.send("✅ Broadcast sent to server console.")
    except Exception as e:
        await ctx.send(f"❌ Failed to send broadcast: {e}")


# error handling for permission
@mcbroadcast.error
async def mcbroadcast_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Usage: !mcbroadcast <message>")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("You don't have permission to broadcast (requires Manage Server).")
    else:
        await ctx.send(f"Error: {error}")


@bot.command(name="mchelp", help="Show help.")
async def mchelp(ctx):
    help_text = f"""
**Minecraft Bot Commands**
`{BOT_PREFIX}status` — check if server port is open & ping.
`{BOT_PREFIX}players` — list who is online.
`{BOT_PREFIX}say <message>` — send a message in-game.
"""
    await ctx.send(help_text)


# ---------- run ----------
if __name__ == "__main__":
    if DISCORD_TOKEN == "YOUR_DISCORD_TOKEN" or not DISCORD_TOKEN:
        print("Please set DISCORD_TOKEN env var.")
        exit(1)
    print("Bot starting...")
    bot.run(DISCORD_TOKEN)
