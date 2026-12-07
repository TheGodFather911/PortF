import asyncio
import os
import discord
from publishing import LIMIT, migrate, publish

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


@client.event
async def on_message(message):
    sender = str(message.author.id)
    if message.author.bot or sender != os.getenv("DISCORD_PUBLISHER") or not message.content.startswith("!law "):
        return
    try:
        pdf = None
        if message.attachments:
            attachment = message.attachments[0]
            if len(message.attachments)!=1 or attachment.size>LIMIT:
                raise ValueError("Joindre un PDF de 8 Mio au maximum.")
            pdf = await attachment.read()
        reply = await asyncio.to_thread(publish,"discord",sender,str(message.id),message.content[5:],pdf)
    except ValueError as exc:
        reply = str(exc)
    await message.reply(reply,allowed_mentions=discord.AllowedMentions.none())


if __name__ == "__main__":
    migrate()
    client.run(os.environ["DISCORD_TOKEN"])
