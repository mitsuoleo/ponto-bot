from bot.commands.ponto import (
    PontoCooldown,
    format_history,
    format_ponto_success,
    format_summary,
    format_today,
    is_admin_user,
    parse_admin_correction_datetime,
    parse_correction_time,
)


def test_format_ponto_success_message_with_next_punch():
    message = format_ponto_success(
        {
            "punch": {"type": "entrada", "timestamp": "2026-06-04T09:00:00-03:00"},
            "next_expected_punch": "saida_intervalo",
        }
    )

    assert message == "Entrada registrada às 09:00. Próxima batida: saída para intervalo."


def test_format_ponto_success_message_for_completed_day():
    message = format_ponto_success(
        {
            "punch": {"type": "saida_final", "timestamp": "2026-06-04T18:00:00-03:00"},
            "work_day": {"work_hours": "8.67"},
            "next_expected_punch": None,
        }
    )

    assert message == "Saída final registrada às 18:00. Dia completo: 8h40 trabalhadas."


def test_format_ponto_success_converts_utc_timestamp_to_sao_paulo_time():
    message = format_ponto_success(
        {
            "punch": {"type": "entrada", "timestamp": "2026-06-04T12:00:00Z"},
            "next_expected_punch": "saida_intervalo",
        }
    )

    assert message.startswith("Entrada registrada às 09:00.")


def test_format_ponto_success_shows_expected_return_after_break_start():
    message = format_ponto_success(
        {
            "punch": {"type": "saida_intervalo", "timestamp": "2026-06-04T12:00:00-03:00"},
            "work_day": {"expected_return": "2026-06-04T12:20:00-03:00"},
            "next_expected_punch": "volta_intervalo",
        }
    )

    assert "Volta prevista: 12:20." in message


def test_format_ponto_success_shows_early_break_return_difference():
    message = format_ponto_success(
        {
            "punch": {"type": "volta_intervalo", "timestamp": "2026-06-04T12:15:00-03:00"},
            "work_day": {"expected_return": "2026-06-04T12:20:00-03:00"},
            "next_expected_punch": "saida_final",
        }
    )

    assert "Intervalo: 5 minutos adiantado." in message


def test_format_ponto_success_shows_late_break_return_difference():
    message = format_ponto_success(
        {
            "punch": {"type": "volta_intervalo", "timestamp": "2026-06-04T12:23:00-03:00"},
            "work_day": {"expected_return": "2026-06-04T12:20:00-03:00"},
            "next_expected_punch": "saida_final",
        }
    )

    assert "Intervalo: 3 minutos atrasado." in message


def test_format_ponto_success_shows_on_time_break_return():
    message = format_ponto_success(
        {
            "punch": {"type": "volta_intervalo", "timestamp": "2026-06-04T12:20:00-03:00"},
            "work_day": {"expected_return": "2026-06-04T12:20:00-03:00"},
            "next_expected_punch": "saida_final",
        }
    )

    assert "Intervalo: no horário." in message


def test_format_today_with_open_day_state():
    message = format_today(
        {
            "work_day": {
                "date": "2026-06-04",
                "entrada": "2026-06-04T12:00:00Z",
                "saida_intervalo": None,
                "volta_intervalo": None,
                "saida_final": None,
                "work_hours": None,
            },
            "next_expected_punch": "saida_intervalo",
        }
    )

    assert "Entrada: 09:00" in message
    assert "Próxima batida: saída para intervalo" in message


def test_format_today_without_work_day():
    message = format_today({"work_day": None, "next_expected_punch": "entrada"})

    assert message == "Nenhuma batida registrada hoje. Próxima batida: entrada."


def test_format_history_lists_recent_days():
    message = format_history(
        {
            "days": [
                {
                    "date": "2026-06-04",
                    "entrada": "2026-06-04T12:00:00Z",
                    "saida_final": "2026-06-04T21:00:00Z",
                    "work_hours": "8.67",
                }
            ]
        }
    )

    assert message == "Histórico recente:\n04/06: 09:00 - 18:00, 8h40 trabalhadas."


def test_cooldown_blocks_repeated_punch_inside_window():
    cooldown = PontoCooldown(seconds=10, now_provider=lambda: 100.0)

    assert cooldown.check_and_mark("42") is False
    assert cooldown.check_and_mark("42") is True

    cooldown.now_provider = lambda: 111.0
    assert cooldown.check_and_mark("42") is False


def test_parse_correction_time_accepts_hh_mm_for_today():
    result = parse_correction_time(
        "09:05",
        now_provider=lambda: "2026-06-04T15:00:00-03:00",
    )

    assert result == "2026-06-04T09:05:00-03:00"


def test_parse_correction_time_rejects_invalid_format():
    try:
        parse_correction_time("9h05", now_provider=lambda: "2026-06-04T15:00:00-03:00")
    except ValueError as error:
        assert str(error) == "Use o formato HH:MM, por exemplo 09:05."
    else:
        raise AssertionError("Expected ValueError")


def test_parse_admin_correction_datetime_accepts_date_and_time():
    result = parse_admin_correction_datetime("08/06/2026", "14:02")

    assert result == "2026-06-08T14:02:00-03:00"


def test_parse_admin_correction_datetime_rejects_invalid_date():
    try:
        parse_admin_correction_datetime("2026-06-08", "14:02")
    except ValueError as error:
        assert str(error) == "Use a data no formato DD/MM/AAAA e horario no formato HH:MM."
    else:
        raise AssertionError("Expected ValueError")


def test_is_admin_user_accepts_configured_discord_id():
    assert is_admin_user("100") is True
    assert is_admin_user("999") is False


def test_format_summary_for_month():
    message = format_summary(
        {
            "period": "month",
            "total_days": 2,
            "completed_days": 1,
            "open_days": 1,
            "total_work_hours": "8.00",
            "average_completed_day_hours": "8.00",
        }
    )

    assert "Resumo do mês" in message
    assert "Total: 8h00" in message
    assert "Dias em aberto: 1" in message
