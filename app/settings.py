from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class PostgresSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="POSTGRES_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    host: str = Field(min_length=1)
    db: str = Field(min_length=1)
    user: str = Field(min_length=1)
    password: SecretStr = Field(min_length=1)


class CalendarSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CALENDAR_", env_file=".env", env_ignore_empty=True, extra="ignore"
    )
    base_url: HttpUrl | None = None
    stub_url: HttpUrl = HttpUrl("http://127.0.0.1:9000")
