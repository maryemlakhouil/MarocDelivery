from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr , field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    APP_NAME: str = "Smart Delivery Management System"
    DEBUG: bool = False

    LLM_API_URL: str = ""
    LLM_API_KEY: SecretStr = SecretStr("")
    LLM_MODEL: str = ""
    LLM_TIMEOUT_SECONDS: float = 30.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )
    
    # --- Sécurité (JWT) ---
    JWT_SECRET_KEY: SecretStr         
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def verifier_cle_secrete(cls, valeur: SecretStr) -> SecretStr:
        if len(valeur.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY doit contenir au moins 32 caractères")
        return valeur

settings = Settings()