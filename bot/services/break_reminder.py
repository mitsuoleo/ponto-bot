import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime

from bot.services.ponto_api import PontoApiClient, PontoApiError


BREAK_REMINDER_MESSAGE = "Seu intervalo de 20 minutos terminou. Registre /ponto para voltar do intervalo."


class BreakReminderScheduler:
    def __init__(
        self,
        api_client: PontoApiClient,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        now_provider: Callable[[], datetime] | None = None,
    ):
        self.api_client = api_client
        self.sleep = sleep
        self.now_provider = now_provider or (lambda: datetime.now().astimezone())
        self._pending_by_user: dict[str, asyncio.Task] = {}

    @property
    def pending_count(self) -> int:
        return len(self._pending_by_user)

    def schedule(self, discord_id: str, user, expected_return: str | None) -> asyncio.Task | None:
        if expected_return is None:
            return None

        current = self._pending_by_user.pop(discord_id, None)
        if current is not None and not current.done():
            current.cancel()

        task = asyncio.create_task(self._send_when_due(discord_id, user, expected_return))
        self._pending_by_user[discord_id] = task
        return task

    async def _send_when_due(self, discord_id: str, user, expected_return: str) -> None:
        try:
            await self.sleep(self._delay_until(expected_return))
            today = await self.api_client.get_today(discord_id)
            if today.get("next_expected_punch") == "volta_intervalo":
                await user.send(BREAK_REMINDER_MESSAGE)
        except asyncio.CancelledError:
            raise
        except PontoApiError:
            return
        except Exception:
            return
        finally:
            current = self._pending_by_user.get(discord_id)
            if current is asyncio.current_task():
                self._pending_by_user.pop(discord_id, None)

    def _delay_until(self, expected_return: str) -> float:
        expected = datetime.fromisoformat(expected_return.replace("Z", "+00:00"))
        now = self.now_provider()
        if now.tzinfo is None:
            now = now.astimezone()
        return max(0.0, (expected - now).total_seconds())
