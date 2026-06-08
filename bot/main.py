import discord
from discord.ext import commands

from app.core.config import settings
from bot.services.ponto_api import PontoApiClient
from bot.services.reminder_poller import ReminderPoller

intents = discord.Intents.default()

bot = commands.Bot(command_prefix="/", intents=intents)
reminder_poller: ReminderPoller | None = None


@bot.event
async def on_ready():
    global reminder_poller
    print(f"PontoBot conectado como {bot.user}")
    if reminder_poller is None:
        api_client = PontoApiClient(settings.API_BASE_URL, settings.INTERNAL_API_TOKEN)
        reminder_poller = ReminderPoller(bot=bot, api_client=api_client)
        reminder_poller.start()
    if settings.DISCORD_GUILD_ID:
        guild = discord.Object(id=int(settings.DISCORD_GUILD_ID))
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
        return
    await bot.tree.sync()


async def main():
    async with bot:
        await bot.load_extension("bot.commands.ponto")
        await bot.start(settings.DISCORD_TOKEN)


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
