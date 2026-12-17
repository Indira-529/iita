from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reads configuration from the .env file so passwords never sit in the code."""
    app_name: str = "IITA"
    database_url: str
    secret_key: str
    frontend_origin: str = "http://localhost:5173"
    access_token_minutes: int = 60      # how long a login stays valid
    ingest_api_key: str = ""            # secret used by monitoring tools to send incidents

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
