"""Загрузка настроек приложения."""

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки MQTT и хранения телеметрии."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        env_ignore_empty=True,
    )

    broker: str = Field(default="broker.hivemq.com", validation_alias="IOT_BROKER_URL")
    port: int = Field(default=1883, ge=1, le=65535, validation_alias="IOT_WORKER_PORT")
    org: str = Field(default="fefu", validation_alias="IOT_ORG")
    student_id: str = Field(default="undefined", validation_alias="IOT_STUDENT_ID")
    weather_suffix: str = Field(default="undefined", validation_alias="IOT_TOPIC_WEATHER")
    led_suffix: str = Field(default="undefined", validation_alias="IOT_TOPIC_LED")
    influx_port: int = Field(default=8086, ge=1, le=65535, validation_alias="IOT_INFLUX_PORT")
    influx_url_override: HttpUrl | None = Field(default=None, validation_alias="IOT_INFLUX_URL")
    token: str = Field(default="undefined", validation_alias="IOT_ADMIN_TOKEN", repr=False)
    bucket: str = Field(default="iot_telemetry", validation_alias="IOT_BUCKET")
    default_device: str = Field(default="esp32-01", validation_alias="DEFAULT_DEVICE")

    @property
    def weather_topic(self) -> str:
        return f"{self.org}/{self.student_id}/{self.weather_suffix}"

    @property
    def led_topic(self) -> str:
        return f"{self.org}/{self.student_id}/{self.led_suffix}"

    @property
    def influx_url(self) -> str:
        """Использовать явный URL или адрес контейнера с настроенным портом."""
        if self.influx_url_override is not None:
            return str(self.influx_url_override).rstrip("/")
        return f"http://influxdb:{self.influx_port}"


def load_settings() -> Settings:
    """Загрузить настройки из окружения и файла dotenv."""
    return Settings()
