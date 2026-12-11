"""Настройки сервиса из переменных окружения и файла `.env` рядом с `app/`."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parent.parent / '.env'


class DBSettings(BaseSettings):

    DB_USER: str
    DB_PASS: str
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str

    @property
    def DB_URL(self) -> str:
        """Адрес БД для SQLAlchemy (драйвер asyncpg)."""
        return f'postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}'

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra='ignore')


class NewsSettings(BaseSettings):


    USERS_URL: str = 'http://daypulse_users_service:8000'
    FEEDS_TTL: int = 600  # секунд хранить загруженные ленты
    FETCH_TIMEOUT: float = 6.0  # секунд на загрузку одной ленты
    MAX_AGE_DAYS: int = 5  # старше не показываем

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra='ignore')


dbsettings = DBSettings()
newssettings = NewsSettings()
