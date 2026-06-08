import pytest

from bot.services.reminder_poller import ReminderPoller


class FakeApiClient:
    def __init__(self, today):
        self.today = today
        self.sent = []
        self.cancelled = []

    async def list_due_reminders(self):
        return {
            "reminders": [
                {"id": "reminder-1", "discord_id": "42", "type": "break_return"},
                {"id": "reminder-2", "discord_id": "43", "type": "end_of_day"},
            ]
        }

    async def get_today(self, discord_id):
        return self.today[discord_id]

    async def mark_reminder_sent(self, reminder_id):
        self.sent.append(reminder_id)

    async def mark_reminder_cancelled(self, reminder_id):
        self.cancelled.append(reminder_id)


class FakeUser:
    def __init__(self):
        self.messages = []

    async def send(self, message):
        self.messages.append(message)


class FakeBot:
    def __init__(self):
        self.users = {"42": FakeUser(), "43": FakeUser()}

    async def fetch_user(self, discord_id):
        return self.users[str(discord_id)]


@pytest.mark.asyncio
async def test_reminder_poller_sends_due_dms_when_still_applicable():
    api_client = FakeApiClient(
        today={
            "42": {"next_expected_punch": "volta_intervalo"},
            "43": {"next_expected_punch": "saida_final"},
        }
    )
    bot = FakeBot()
    poller = ReminderPoller(bot=bot, api_client=api_client)

    await poller.poll_once()

    assert bot.users["42"].messages == [
        "Seu intervalo de 20 minutos terminou. Registre /ponto para voltar do intervalo."
    ]
    assert bot.users["43"].messages == [
        "Você ainda não registrou a saída final. Registre /ponto para encerrar o dia."
    ]
    assert api_client.sent == ["reminder-1", "reminder-2"]
    assert api_client.cancelled == []


@pytest.mark.asyncio
async def test_reminder_poller_cancels_due_reminders_that_no_longer_apply():
    api_client = FakeApiClient(
        today={
            "42": {"next_expected_punch": "saida_final"},
            "43": {"next_expected_punch": None},
        }
    )
    bot = FakeBot()
    poller = ReminderPoller(bot=bot, api_client=api_client)

    await poller.poll_once()

    assert bot.users["42"].messages == []
    assert bot.users["43"].messages == []
    assert api_client.sent == []
    assert api_client.cancelled == ["reminder-1", "reminder-2"]
