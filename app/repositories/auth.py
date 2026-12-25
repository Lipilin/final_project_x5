from datetime import datetime

from sqlalchemy import delete, func, select

from app.models import AccessToken, User
from app.repositories.base import BaseRepository
from app.schemas.auth import AuthenticatedUser


class AuthRepository(BaseRepository):
    async def get_credentials(self, username: str) -> tuple[int, str] | None:
        statement = select(User.id, User.password_hash).where(User.username == username)
        row = (await self.session.execute(statement)).one_or_none()
        return (row.id, row.password_hash) if row is not None else None

    async def save_token(self, user_id: int, token_hash: str, expires_at: datetime) -> None:
        await self.session.execute(delete(AccessToken).where(AccessToken.expires_at <= func.now()))
        self.session.add(AccessToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at))

    async def get_user_by_token(self, token_hash: str) -> AuthenticatedUser | None:
        statement = (
            select(User.id, User.role)
            .join(AccessToken, AccessToken.user_id == User.id)
            .where(AccessToken.token_hash == token_hash, AccessToken.expires_at > func.now())
        )
        row = (await self.session.execute(statement)).one_or_none()
        return AuthenticatedUser(id=row.id, role=row.role) if row is not None else None
