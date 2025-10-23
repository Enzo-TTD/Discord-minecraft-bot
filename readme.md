# Minecraft Discord Bot

A simple and lightweight Discord bot to check the status of your Minecraft server, list online players, and broadcast messages from Discord to the game.

## Features

*   **Server Status**: Check if the Minecraft server is online and view its latency.
*   **Player List**: See who is currently playing on the server.
*   **Broadcast Messages**: Send messages from a Discord channel directly into the Minecraft server chat.

## Commands

*   `!status` - Checks the TCP connection to the Minecraft server to see if it's online and reports the ping.
*   `!players` - Lists the players currently online. It uses RCON for an accurate list, but falls back to a server ping if RCON is not available.
*   `!say <message>` - Sends a message to everyone on the Minecraft server. (Requires "Manage Server" permission in Discord).
*   `!mchelp` - Displays a list of available commands.

## Setup Instructions

Follow these steps to get the bot up and running.

### 1. Prerequisites

*   Python 3.8 or higher
*   A Discord Bot Token. You can create a bot and get a token from the [Discord Developer Portal](https://discord.com/developers/applications).
*   A running Minecraft Java Edition server with RCON enabled.

### 2. Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/Enzo-TTD/discord-minecraft-bot
    cd discord-minecraft-bot
    ```

2.  **Install the required Python libraries:**
    ```bash
    pip install -r requirements.txt
    ```

### 3. Configuration

1.  **Create a `.env` file** in the same directory as the bot script. This file will store your secret keys and server information.

2.  **Copy and paste the following** into your `.env` file and fill in the values with your own information.

    ```env
    # Discord Bot Configuration
    DISCORD_TOKEN="YOUR_DISCORD_BOT_TOKEN"
    BOT_PREFIX="!"

    # Minecraft Server Configuration
    MINECRAFT_HOST="127.0.0.1"
    MINECRAFT_PORT="25565"

    # (Optional) For the !status command to check public IP/domain
    MINECRAFT_PUBLIC_HOST="your-server-domain.com" 

    # RCON Configuration (for !players and !say)
    RCON_HOST="127.0.0.1" # Often the same as MINECRAFT_HOST
    RCON_PORT="25575"
    RCON_PASSWORD="YOUR_RCON_PASSWORD"
    ```

    **Important**: Remember to add `.env` to your `.gitignore` file to keep your credentials secure.

### 4. Running the Bot

Once you have completed the setup and configuration, you can start the bot with the following command:

```bash
python bot.py
```

Invite the bot to your Discord server and start using the commands