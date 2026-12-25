from asyncio import to_thread
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from secrets import token_urlsafe

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.constants import ACCESS_TOKEN_TTL
from app.database import SessionFactory
from app.repositories.protocols import AuthRepositoryFactory
from app.schemas.auth import AuthenticatedUser


@dataclass
class AuthService:
    session_factory: SessionFactory
    auth: AuthRepositoryFactory

    async def issue_token(self, username: str, password: str) -> str | None:
        async with self.session_factory() as session:
            credentials = await self.auth(session).get_credentials(username)
        if credentials is None:
            return None

        user_id, password_hash = credentials
        try:
            await to_thread(PasswordHasher().verify, password_hash, password)
        except (InvalidHashError, VerificationError):
            return None

        token = token_urlsafe(32)
        expires_at = datetime.now(UTC) + ACCESS_TOKEN_TTL
        async with self.session_factory.begin() as session:
            await self.auth(session).save_token(user_id, sha256(token.encode()).hexdigest(), expires_at)
        return token

    async def authenticate(self, token: str) -> AuthenticatedUser | None:
        async with self.session_factory() as session:
            return await self.auth(session).get_user_by_token(sha256(token.encode()).hexdigest())
