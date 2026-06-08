import asyncio

import pytest

from bot.services.break_reminder import BreakReminderScheduler


class FakeApiClient:
    def __init__(self, next_expected_punch: str):
        self.next_expected_punch = next_expected_punch
        self.requests: list[str] = []

    async def get_today(self, discord_id: str) -> dict:
        self.requests.append(discord_id)
        return {"next_expected_punch": self.next_expected_punch}


class FakeUser:
    def __init__(self):
        self.messages: list[str] = []

    async def send(self, message: str):
        self.messages.append(message)


async def immediate_sleep(delay: float):
    await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_break_reminder_sends_dm_when_user_is_still_on_break():
    api_client = FakeApiClient(next_expected_punch="volta_intervalo")
    scheduler = BreakReminderScheduler(api_client=api_client, sleep=immediate_sleep)
    user = FakeUser()

    task = scheduler.schedule(
        discord_id="42",
        user=user,
        expected_return="2026-06-05T12:20:00-03:00",
    )
    await task

    assert api_client.requests == ["42"]
    assert user.messages == [
        "Seu intervalo de 20 minutos terminou. Registre /ponto para voltar do intervalo."
    ]


@pytest.mark.asyncio
async def test_break_reminder_skips_dm_when_user_already_returned():
    api_client = FakeApiClient(next_expected_punch="saida_final")
    scheduler = BreakReminderScheduler(api_client=api_client, sleep=immediate_sleep)
    user = FakeUser()

    task = scheduler.schedule(
        discord_id="42",
        user=user,
        expected_return="2026-06-05T12:20:00-03:00",
    )
    await task

    assert api_client.requests == ["42"]
    assert user.messages == []


@pytest.mark.asyncio
async def test_break_reminder_replaces_existing_pending_reminder_for_user():
    api_client = FakeApiClient(next_expected_punch="volta_intervalo")
    never_released = asyncio.Event()

    async def blocked_sleep(delay: float):
        await never_released.wait()

    scheduler = BreakReminderScheduler(api_client=api_client, sleep=blocked_sleep)
    user = FakeUser()

    first_task = scheduler.schedule(
        discord_id="42",
        user=user,
        expected_return="2026-06-05T12:20:00-03:00",
    )
    second_task = scheduler.schedule(
        discord_id="42",
        user=user,
        expected_return="2026-06-05T12:30:00-03:00",
    )

    assert first_task.cancelling() == 1
    assert scheduler.pending_count == 1

    second_task.cancel()
    await asyncio.gather(first_task, second_task, return_exceptions=True)
