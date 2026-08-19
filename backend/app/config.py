from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # 基本設定
    APP_NAME: str = "Weekly Report System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # 資料庫
    DATABASE_URL: str = "sqlite:///./data/treports.db"

    # 上傳檔案路徑
    UPLOAD_DIR: Path = Path("./data/uploads")
    MAX_UPLOAD_SIZE: int = 50 * 1024 * 1024  # 50MB

    # 本地管理者與金鑰
    ADMIN_USERNAME: str = "Admin"
    ADMIN_PASSWORD: str = "Futsu@Mis"
    SECRET_KEY: str = "weekly-report-secret-key-2026"

    # Keycloak OAuth2
    KEYCLOAK_BASE_URL: str
    KEYCLOAK_REALM: str = "staff"
    KEYCLOAK_CLIENT_ID: str = "oauth2-proxy"
    KEYCLOAK_CLIENT_SECRET: str
    KEYCLOAK_SCOPE: str = "openid profile email"

    @property
    def keycloak_token_url(self) -> str:
        return f"{self.KEYCLOAK_BASE_URL}/realms/{self.KEYCLOAK_REALM}/protocol/openid-connect/token"

    @property
    def keycloak_userinfo_url(self) -> str:
        return f"{self.KEYCLOAK_BASE_URL}/realms/{self.KEYCLOAK_REALM}/protocol/openid-connect/userinfo"

    @property
    def keycloak_jwks_url(self) -> str:
        return f"{self.KEYCLOAK_BASE_URL}/realms/{self.KEYCLOAK_REALM}/protocol/openid-connect/certs"

    @property
    def keycloak_issuer(self) -> str:
        return f"{self.KEYCLOAK_BASE_URL}/realms/{self.KEYCLOAK_REALM}"

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
