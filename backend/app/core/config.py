from functools import lru_cache

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class ConfiguracionInvalida(RuntimeError):
    """Falta o es inválida alguna variable de entorno obligatoria."""


class Settings(BaseSettings):
    """Configuración leída SOLO de variables de entorno (sin .env implícito)."""

    model_config = SettingsConfigDict(extra="ignore")

    app_env: str = "local"
    db_host: str
    db_port: int = 3306
    db_user: str
    db_password: str
    db_name: str

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


def cargar_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as e:
        faltantes = [str(err["loc"][0]).upper() for err in e.errors()]
        raise ConfiguracionInvalida(
            "Configuración inválida. Revisa estas variables de entorno: "
            + ", ".join(faltantes)
            + " (ver .env.example)"
        ) from None


@lru_cache
def get_settings() -> Settings:
    return cargar_settings()
