import discord
import pytest
from discord.ext import commands

from bot.main import intents


def test_bot_does_not_request_message_content_intent():
    assert intents.message_content is False


@pytest.mark.asyncio
async def test_bot_loads_admin_command_group():
    test_bot = commands.Bot(command_prefix="/", intents=discord.Intents.default())

    await test_bot.load_extension("bot.commands.ponto")

    command_names = {command.name for command in test_bot.tree.get_commands()}
    admin = next(command for command in test_bot.tree.get_commands() if command.name == "admin")
    subcommand_names = {command.name for command in admin.commands}

    assert "admin" in command_names
    assert "meu_id" in command_names
    assert {"hoje", "resumo", "corrigir", "exportar"} <= subcommand_names
