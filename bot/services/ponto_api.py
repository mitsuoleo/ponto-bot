import httpx
from email.message import Message


class PontoApiError(Exception):
    pass


class PontoApiClient:
    def __init__(
        self,
        base_url: str,
        internal_token: str,
        http_client: httpx.AsyncClient | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.internal_token = internal_token
        self.http_client = http_client

    async def register_punch(self, discord_id: str, username: str) -> dict:
        payload = {"discord_id": discord_id, "username": username}

        if self.http_client is not None:
            return await self._post_punch(self.http_client, payload)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._post_punch(http_client, payload)

    async def get_today(self, discord_id: str) -> dict:
        if self.http_client is not None:
            return await self._get_today(self.http_client, discord_id)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._get_today(http_client, discord_id)

    async def get_history(self, discord_id: str, days: int = 7) -> dict:
        if self.http_client is not None:
            return await self._get_history(self.http_client, discord_id, days)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._get_history(http_client, discord_id, days)

    async def get_summary(self, discord_id: str, period: str) -> dict:
        if self.http_client is not None:
            return await self._get_summary(self.http_client, discord_id, period)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._get_summary(http_client, discord_id, period)

    async def correct_punch(self, discord_id: str, punch_type: str, timestamp: str) -> dict:
        payload = {"discord_id": discord_id, "punch_type": punch_type, "timestamp": timestamp}
        if self.http_client is not None:
            return await self._patch_correction(self.http_client, payload)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._patch_correction(http_client, payload)

    async def export_monthly(self, discord_id: str, year: int, month: int) -> tuple[str, bytes]:
        if self.http_client is not None:
            return await self._get_monthly_export(self.http_client, discord_id, year, month)

        async with httpx.AsyncClient(timeout=20.0) as http_client:
            return await self._get_monthly_export(http_client, discord_id, year, month)

    async def list_due_reminders(self) -> dict:
        if self.http_client is not None:
            return await self._get_due_reminders(self.http_client)

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            return await self._get_due_reminders(http_client)

    async def mark_reminder_sent(self, reminder_id: str) -> None:
        if self.http_client is not None:
            await self._post_reminder_status(self.http_client, reminder_id, "sent")
            return

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            await self._post_reminder_status(http_client, reminder_id, "sent")

    async def mark_reminder_cancelled(self, reminder_id: str) -> None:
        if self.http_client is not None:
            await self._post_reminder_status(self.http_client, reminder_id, "cancelled")
            return

        async with httpx.AsyncClient(timeout=10.0) as http_client:
            await self._post_reminder_status(http_client, reminder_id, "cancelled")

    async def _post_punch(self, http_client: httpx.AsyncClient, payload: dict) -> dict:
        response = await http_client.post(
            f"{self.base_url}/api/v1/punch/",
            json=payload,
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _get_today(self, http_client: httpx.AsyncClient, discord_id: str) -> dict:
        response = await http_client.get(
            f"{self.base_url}/api/v1/punch/today",
            params={"discord_id": discord_id},
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _get_history(self, http_client: httpx.AsyncClient, discord_id: str, days: int) -> dict:
        response = await http_client.get(
            f"{self.base_url}/api/v1/report/history",
            params={"discord_id": discord_id, "days": days},
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _get_summary(self, http_client: httpx.AsyncClient, discord_id: str, period: str) -> dict:
        response = await http_client.get(
            f"{self.base_url}/api/v1/report/summary",
            params={"discord_id": discord_id, "period": period},
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _patch_correction(self, http_client: httpx.AsyncClient, payload: dict) -> dict:
        response = await http_client.patch(
            f"{self.base_url}/api/v1/punch/correct",
            json=payload,
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _get_monthly_export(
        self,
        http_client: httpx.AsyncClient,
        discord_id: str,
        year: int,
        month: int,
    ) -> tuple[str, bytes]:
        response = await http_client.get(
            f"{self.base_url}/api/v1/report/export/monthly",
            params={"discord_id": discord_id, "year": year, "month": month},
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return self._filename_from_response(response), response.content

    async def _get_due_reminders(self, http_client: httpx.AsyncClient) -> dict:
        response = await http_client.get(
            f"{self.base_url}/api/v1/reminders/due",
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))
        return response.json()

    async def _post_reminder_status(self, http_client: httpx.AsyncClient, reminder_id: str, status: str) -> None:
        response = await http_client.post(
            f"{self.base_url}/api/v1/reminders/{reminder_id}/{status}",
            headers=self._headers(),
        )
        if response.is_error:
            raise PontoApiError(self._extract_error_detail(response))

    @staticmethod
    def _filename_from_response(response: httpx.Response) -> str:
        disposition = response.headers.get("content-disposition")
        if not disposition:
            return "pontobot-relatorio.xlsx"
        message = Message()
        message["content-disposition"] = disposition
        filename = message.get_filename()
        return filename or "pontobot-relatorio.xlsx"

    def _headers(self) -> dict[str, str]:
        return {"X-Internal-Token": self.internal_token}

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str:
        try:
            body = response.json()
        except ValueError:
            return "Nao foi possivel registrar o ponto agora."

        detail = body.get("detail")
        if isinstance(detail, str):
            return detail
        return "Nao foi possivel registrar o ponto agora."
