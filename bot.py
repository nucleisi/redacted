import json
import os
import re
from pathlib import Path

import discord
from discord import app_commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

OPT_OUT_FILE = Path(__file__).parent / "opt_out.json"


def load_opted_out() -> set[int]:
    try:
        return set(json.loads(OPT_OUT_FILE.read_text()))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_opted_out() -> None:
    OPT_OUT_FILE.write_text(json.dumps(sorted(opted_out)))


opted_out: set[int] = load_opted_out()

intents = discord.Intents.default()
intents.message_content = True


class NickBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()


client = NickBot()

IM_PATTERN = re.compile(
    r"\b(?:i['’]?m|i am)\s+(.+?)\s*(?:[.,!?;\n]|$)",
    re.IGNORECASE,
)

MAX_NICK_LENGTH = 32


@client.tree.command(
    name="toggle",
    description="toggle the nickname changing on or off",
)
@app_commands.guild_only()
async def toggle(interaction: discord.Interaction):
    uid = interaction.user.id

    if uid in opted_out:
        opted_out.discard(uid)
        msg = "okay, i can change your nickname. have fun"
    else:
        opted_out.add(uid)
        msg = "okay, i won't touch your nickname anymore. run /toggle again to turn it back on!"

    save_opted_out()
    await interaction.response.send_message(msg, ephemeral=True)


@client.event
async def on_ready():
    print(f"logged in as {client.user} (id: {client.user.id})")


@client.event
async def on_message(message: discord.Message):
    if message.author.bot or message.guild is None:
        return

    if message.author.id in opted_out:
        return

    match = IM_PATTERN.search(message.content)
    if not match:
        return

    new_nick = match.group(1).strip()[:MAX_NICK_LENGTH]
    if not new_nick:
        return

    try:
        await message.author.edit(nick=new_nick, reason="they said 'i'm ...'")
    except discord.Forbidden:
        print(f"can't rename {message.author} (missing permission or role too high)")
        return
    except discord.HTTPException as e:
        print(f"failed to rename {message.author}: {e}")
        return

    await message.channel.send(
        f"hi {new_nick}, i'm {client.user.display_name}",
        allowed_mentions=discord.AllowedMentions.none(),
    )


client.run(TOKEN)
