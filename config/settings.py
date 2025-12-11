"""Application configuration management"""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings from environment variables"""

    # Google Cloud Configuration
    google_cloud_project: str = os.getenv("GOOGLE_CLOUD_PROJECT", "avisia-analytics")
    google_cloud_region: str = os.getenv("GOOGLE_CLOUD_REGION", "europe-west1")
    gcs_bucket_name: str = os.getenv("GCS_BUCKET_NAME", "avisia-tracking-gov-agent")

    # BigQuery Configuration
    bq_dataset_id: str = os.getenv("BQ_DATASET_ID", "analytics_271196011")
    bq_table_pattern: str = os.getenv("BQ_TABLE_PATTERN", "events_*")

    # OAuth 2.0 Configuration
    oauth_client_secret_name: str = os.getenv("OAUTH_CLIENT_SECRET_NAME", "oauth-client-credentials")
    oauth_redirect_uri: str = os.getenv("OAUTH_REDIRECT_URI", "http://localhost:8501")
    oauth_scopes: list[str] = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/cloud-platform"
    ]

    # GenAI Configuration
    genai_model: str = os.getenv("GENAI_MODEL", "gemini-2.5-flash")
    genai_location: str = os.getenv("GENAI_LOCATION", "europe-west1")
    genai_temperature: float = 0.2  # Low temperature for consistent output
    genai_max_tokens: int = 16384  # Increased for larger tagging plans (~$0.005 per call)
    
    # Pricing (Gemini 1.5 Flash) - per 1M tokens
    genai_input_price_per_1m: float = 0.075
    genai_output_price_per_1m: float = 0.30

    # GCS Paths
    gcs_tagging_plan_prefix: str = "tagging-plan/"
    gcs_normalized_prefix: str = "normalized-tagging-plan/"

    # Application Settings
    app_title: str = os.getenv("APP_TITLE", "Avisia Tracking Governance Agent")
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Dataplex Configuration
    dataplex_lake_id: str = "analytics-lake"
    dataplex_zone_id: str = "governance-zone"

    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.app_env.lower() == "production"

    @property
    def gcs_bucket_uri(self) -> str:
        """Get GCS bucket URI"""
        return f"gs://{self.gcs_bucket_name}"

    @property
    def bq_full_table_id(self) -> str:
        """Get full BigQuery table ID"""
        return f"{self.google_cloud_project}.{self.bq_dataset_id}.{self.bq_table_pattern}"

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
