"""Загрузка настроек приложения."""

from pydantic import (
    AliasChoices,
    Field,
    HttpUrl,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_BROKER = "broker.hivemq.com"


class Settings(BaseSettings):
    """Настройки MQTT и хранения телеметрии."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        env_ignore_empty=True,
        hide_input_in_errors=True,
    )

    broker: str = Field(default=DEFAULT_BROKER, validation_alias="IOT_BROKER_URL")
    port: int = Field(default=1883, ge=1, le=65535, validation_alias="IOT_WORKER_PORT")
    org: str = Field(default="fefu", validation_alias="IOT_ORG")
    student_id: str = Field(
        default="undefined",
        validation_alias=AliasChoices("IOT_STUDENT_ID", "STUDENT_ID"),
    )
    weather_suffix: str = Field(default="undefined", validation_alias="IOT_TOPIC_WEATHER")
    led_suffix: str = Field(default="undefined", validation_alias="IOT_TOPIC_LED")
    override_suffix: str = Field(default="override", validation_alias="IOT_TOPIC_OVERRIDE")
    influx_port: int = Field(default=8086, ge=1, le=65535, validation_alias="IOT_INFLUX_PORT")
    influx_url_override: HttpUrl | None = Field(default=None, validation_alias="IOT_INFLUX_URL")
    influx_write_token: SecretStr | None = Field(default=None, validation_alias="INFLUX_WRITE_TOKEN")
    bucket: str = Field(default="iot_telemetry", validation_alias="IOT_BUCKET")
    default_device: str = Field(default="esp32-01", validation_alias="DEFAULT_DEVICE")
    operator_pin: SecretStr | None = Field(default=None, validation_alias="OPERATOR_PIN")
    telegram_bot_token: SecretStr | None = Field(default=None, validation_alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: int | None = Field(default=None, validation_alias="TELEGRAM_CHAT_ID")

    @field_validator("operator_pin")
    @classmethod
    def validate_pin(cls, pin: SecretStr | None) -> SecretStr | None:
        """Сохранить ведущие нули и проверить формат операторского PIN."""
        if pin is not None:
            value = pin.get_secret_value()
            if len(value) != 4 or not value.isascii() or not value.isdecimal():
                raise ValueError("OPERATOR_PIN должен содержать четыре цифры ASCII")
        return pin

    @model_validator(mode="after")
    def validate_override_topic(self) -> Settings:
        """Проверить, что команды режима идут в отдельный MQTT-топик."""
        if self.override_topic in {self.weather_topic, self.led_topic}:
            raise ValueError("IOT_TOPIC_OVERRIDE должен отличаться от топиков телеметрии и LED")
        return self

    @property
    def weather_topic(self) -> str:
        return f"{self.org}/{self.student_id}/{self.weather_suffix}"

    @property
    def led_topic(self) -> str:
        return f"{self.org}/{self.student_id}/{self.led_suffix}"

    @property
    def override_topic(self) -> str:
        return f"{self.org}/{self.student_id}/{self.override_suffix}"

    @property
    def token(self) -> str:
        """Возвращает выделенный токен записи для worker."""
        if self.influx_write_token is None:
            raise ValueError("Для worker требуется INFLUX_WRITE_TOKEN")
        return self.influx_write_token.get_secret_value()

    def require_private_broker(self) -> None:
        """Требует настроить брокер ручного управления вместо публичного по умолчанию."""
        if self.broker.rstrip(".").lower() == DEFAULT_BROKER:
            raise ValueError("Для ручного управления настройте закрытый MQTT-брокер в IOT_BROKER_URL")

    @property
    def influx_url(self) -> str:
        """Использовать явный URL или адрес контейнера с настроенным портом."""
        if self.influx_url_override is not None:
            return str(self.influx_url_override).rstrip("/")
        return f"http://influxdb:{self.influx_port}"


def load_settings() -> Settings:
    """Загрузить настройки из окружения и файла dotenv."""
    return Settings()
