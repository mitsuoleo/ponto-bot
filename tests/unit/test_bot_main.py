from bot.main import intents


def test_bot_does_not_request_message_content_intent():
    assert intents.message_content is False
