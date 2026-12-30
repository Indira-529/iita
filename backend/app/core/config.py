from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reads configuration from the .env file so passwords never sit in the code."""
    app_name: str = "IITA"
    database_url: str
    secret_key: str
    frontend_origin: str = "http://localhost:5173"
    access_token_minutes: int = 60      # how long a login stays valid
    ingest_api_key: str = ""            # secret used by monitoring tools to send incidents

    # Evidence collection (Step 4). IITA can only look at the machine it runs on.
    local_server_name: str = "TEST-SERVER-01"      # the incident server this laptop stands for
    watched_services: str = "Spooler,EventLog"     # Windows services to report, comma separated
    testapp_url: str = "http://127.0.0.1:9100"     # the Incident Lab test application
    app_log_path: str = ""                         # empty = use testbed/logs/testapp.log

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
