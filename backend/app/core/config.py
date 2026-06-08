from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "GPS Tracking Platform"
    DEBUG: bool = True

    # PostgreSQL + PostGIS
    DATABASE_URL: str = (
        "postgresql+asyncpg://gps:gps123@db:5432/gps_platform"
    )

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # JWT
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-secure-random-key"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours

    # TCP Server for device connections
    TCP_SERVER_HOST: str = "0.0.0.0"
    TCP_SERVER_PORT: int = 8800

    # MQTT
    MQTT_BROKER_HOST: str = "mqtt"
    MQTT_BROKER_PORT: int = 1883
    MQTT_TOPIC_PREFIX: str = "gps/devices"

    # Admin seed
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    class Config:
        env_file = ".env"
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
