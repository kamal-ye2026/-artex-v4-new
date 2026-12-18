import os
from dotenv import load_dotenv
load_dotenv()
class Settings:
    APP_NAME=os.getenv("ARTEX_NAME","ARTEX CORE V4")
    VERSION=os.getenv("ARTEX_VERSION","0.2.0")
    ENVIRONMENT=os.getenv("ARTEX_ENV","production")
    DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./artex.db")
    API_TOKEN=os.getenv("ARTEX_API_TOKEN","")
    OPENAI_API_KEY=os.getenv("OPENAI_API_KEY","")
    OPENAI_MODEL=os.getenv("OPENAI_MODEL","gpt-4o-mini")
    BOOTSTRAP_ADMIN_USERNAME=os.getenv("ARTEX_ADMIN_USERNAME","")
    BOOTSTRAP_ADMIN_PASSWORD=os.getenv("ARTEX_ADMIN_PASSWORD","")
    BOOTSTRAP_USER_USERNAME=os.getenv("ARTEX_USER_USERNAME","")
    BOOTSTRAP_USER_PASSWORD=os.getenv("ARTEX_USER_PASSWORD","")
    CORS_ORIGINS=[x.strip() for x in os.getenv("CORS_ORIGINS","").split(",") if x.strip()]
    API_PREFIX="/api/v1"
settings=Settings()
