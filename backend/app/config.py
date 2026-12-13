from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "openai/gpt-oss-20b"
    allowed_origins: str = "http://localhost:3000"
    content_dir: Path = ROOT / "content"

    per_ip_per_minute: int = 5
    per_ip_per_day: int = 40
    global_per_day: int = 150
    # Number of trusted reverse proxies in front of the app (0 when run locally).
    trusted_proxy_hops: int = 0
    max_body_bytes: int = 16_000
    max_output_tokens: int = 600
    request_timeout_s: float = 30.0

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]
