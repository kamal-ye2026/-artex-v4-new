import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME = os.getenv("ARTEX_NAME", "ARTEX CORE V4")
    VERSION = os.getenv("ARTEX_VERSION", "0.1.0")
    ENVIRONMENT = os.getenv("ARTEX_ENV", "development")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./artex.db")
    API_TOKEN = os.getenv("ARTEX_API_TOKEN", "")
    CORS_ORIGINS = [
        item.strip()
        for item in os.getenv("CORS_ORIGINS", "http://localhost:8000").split(",")
        if item.strip()
    ]
    API_PREFIX = "/api/v1"


settings = Settings()
