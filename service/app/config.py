import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[1]


def database_url() -> URL:
    load_dotenv(ROOT / ".env")
    if url := os.getenv("DATABASE_URL"):
        return make_url(url)
    if host := os.getenv("POSTGRES_HOST"):
        return URL.create(
            "postgresql+psycopg",
            username="forecast",
            password=os.environ["POSTGRES_PASSWORD"],
            host=host,
            port=5432,
            database="forecast",
        )
    return URL.create("sqlite", database=str(ROOT / "forecast.db"))


@dataclass(frozen=True)
class Settings:
    db_url: URL
    jwt_secret: str = field(repr=False)
    admin_password: str = field(repr=False)
    admin_user: str = "admin"

    @classmethod
    def from_env(cls) -> "Settings":
        url = database_url()
        key, password = os.environ["JWT_SECRET"], os.environ["ADMIN_PASSWORD"]
        if len(key) < 32 or len(password) < 12 or key == password:
            raise ValueError("Нужны разные JWT_SECRET и ADMIN_PASSWORD длиной от 32 и 12 символов")
        return cls(url, key, password, os.getenv("ADMIN_USER", "admin"))
