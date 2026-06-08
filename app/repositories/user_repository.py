from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_id(self, user_id: UUID) -> Optional[User]:
        return self.db.query(User).filter(User.id == user_id).first()

    def find_by_discord_id(self, discord_id: str) -> Optional[User]:
        return self.db.query(User).filter(User.discord_id == discord_id).first()

    def get_by_discord_id(self, discord_id: str) -> Optional[User]:
        return self.find_by_discord_id(discord_id)

    def find_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    def save(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_discord_user(self, discord_id: str, username: str) -> User:
        return self.save(User(discord_id=discord_id, username=username))
