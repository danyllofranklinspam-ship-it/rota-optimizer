from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Rota Optimizer Web"
    data_dir: Path = Path("data/jobs")
    google_maps_api_key: str = ""
    enable_google_validation: bool = False
    default_country: str = "PT"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
