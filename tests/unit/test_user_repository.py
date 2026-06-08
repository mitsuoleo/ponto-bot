from app.repositories.user_repository import UserRepository


def test_user_repository_exposes_discord_user_contract():
    assert hasattr(UserRepository, "get_by_discord_id")
    assert hasattr(UserRepository, "create_discord_user")
