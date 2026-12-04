from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str | None = None
    allowed_email_domain: str = 'kahedu.edu.in'
    session_secret: str | None = None
    max_upload_bytes: int = 10 * 1024 * 1024

    @property
    def sqlalchemy_url(self) -> str | None:
        if not self.database_url:
            return None
        return self.database_url.replace('mysql://', 'mysql+pymysql://', 1) if self.database_url.startswith('mysql://') else self.database_url

@lru_cache
def get_settings() -> Settings:
    return Settings()
