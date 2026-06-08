import json

import httpx
import pytest

from bot.services.ponto_api import PontoApiClient, PontoApiError


@pytest.mark.asyncio
async def test_register_punch_sends_discord_identity_to_api():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url == "http://api.test/api/v1/punch/"
        assert request.headers["x-internal-token"] == "secret"
        assert json.loads(request.content) == {"discord_id": "42", "username": "Ana"}
        return httpx.Response(
            status_code=201,
            json={
                "punch": {"type": "entrada", "timestamp": "2026-06-04T09:00:00-03:00"},
                "next_expected_punch": "saida_intervalo",
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.register_punch(discord_id="42", username="Ana")

    assert result["punch"]["type"] == "entrada"
    assert result["next_expected_punch"] == "saida_intervalo"


@pytest.mark.asyncio
async def test_register_punch_raises_api_error_with_response_detail():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code=422, json={"detail": "Dia de trabalho ja esta completo"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        with pytest.raises(PontoApiError) as error:
            await client.register_punch(discord_id="42", username="Ana")

    assert str(error.value) == "Dia de trabalho ja esta completo"


@pytest.mark.asyncio
async def test_get_today_requests_current_day_state():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url == "http://api.test/api/v1/punch/today?discord_id=42"
        return httpx.Response(status_code=200, json={"work_day": None, "next_expected_punch": "entrada"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.get_today(discord_id="42")

    assert result["next_expected_punch"] == "entrada"


@pytest.mark.asyncio
async def test_get_history_requests_recent_days():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url == "http://api.test/api/v1/report/history?discord_id=42&days=7"
        return httpx.Response(status_code=200, json={"days": []})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.get_history(discord_id="42", days=7)

    assert result == {"days": []}


@pytest.mark.asyncio
async def test_get_summary_requests_period_totals():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url == "http://api.test/api/v1/report/summary?discord_id=42&period=month"
        return httpx.Response(status_code=200, json={"period": "month"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.get_summary(discord_id="42", period="month")

    assert result == {"period": "month"}


@pytest.mark.asyncio
async def test_correct_punch_sends_type_and_timestamp():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "PATCH"
        assert request.url == "http://api.test/api/v1/punch/correct"
        assert json.loads(request.content) == {
            "discord_id": "42",
            "punch_type": "entrada",
            "timestamp": "2026-06-04T09:05:00-03:00",
        }
        return httpx.Response(status_code=200, json={"work_day": {"date": "2026-06-04"}})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.correct_punch(
            discord_id="42",
            punch_type="entrada",
            timestamp="2026-06-04T09:05:00-03:00",
        )

    assert result["work_day"]["date"] == "2026-06-04"


@pytest.mark.asyncio
async def test_export_monthly_downloads_xlsx_content():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url == "http://api.test/api/v1/report/export/monthly?discord_id=42&year=2026&month=6"
        return httpx.Response(
            status_code=200,
            content=b"PK-xlsx",
            headers={"content-disposition": 'attachment; filename="pontobot-2026-06.xlsx"'},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        filename, content = await client.export_monthly(discord_id="42", year=2026, month=6)

    assert filename == "pontobot-2026-06.xlsx"
    assert content == b"PK-xlsx"


@pytest.mark.asyncio
async def test_list_due_reminders_requests_pending_items():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url == "http://api.test/api/v1/reminders/due"
        assert request.headers["x-internal-token"] == "secret"
        return httpx.Response(status_code=200, json={"reminders": []})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        result = await client.list_due_reminders()

    assert result == {"reminders": []}


@pytest.mark.asyncio
async def test_mark_reminder_sent_posts_status_update():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url == "http://api.test/api/v1/reminders/reminder-1/sent"
        return httpx.Response(status_code=204)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        await client.mark_reminder_sent("reminder-1")


@pytest.mark.asyncio
async def test_mark_reminder_cancelled_posts_status_update():
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url == "http://api.test/api/v1/reminders/reminder-1/cancelled"
        return httpx.Response(status_code=204)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = PontoApiClient(base_url="http://api.test", internal_token="secret", http_client=http_client)

        await client.mark_reminder_cancelled("reminder-1")
