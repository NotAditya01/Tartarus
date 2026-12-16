from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_version: str = "0.1.0"
    frontend_origin: str = "http://localhost:5173"
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "tartarus"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
