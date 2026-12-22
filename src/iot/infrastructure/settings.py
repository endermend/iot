"""Загрузка настроек приложения."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Настройки MQTT и хранения телеметрии."""

    broker: str
    port: int
    weather_topic: str
    led_topic: str
    influx_url: str
    token: str
    org: str
    bucket: str
    default_device: str


def load_settings() -> Settings:
    """Загрузить настройки из окружения и файла dotenv."""
    load_dotenv()
    org = os.getenv("IOT_ORG", "fefu")
    prefix = f'{org}/{os.getenv("IOT_STUDENT_ID", "undefined")}/'
    return Settings(
        broker=os.getenv("IOT_BROKER_URL", "broker.hivemq.com"),
        port=int(os.getenv("IOT_WORKER_PORT", "1883")),
        weather_topic=prefix + os.getenv("IOT_TOPIC_WEATHER", "undefined"),
        led_topic=prefix + os.getenv("IOT_TOPIC_LED", "undefined"),
        influx_url=f'http://influxdb:{os.getenv("IOT_INFLUX_PORT", "8086")}',
        token=os.getenv("IOT_ADMIN_TOKEN", "undefined"),
        org=org,
        bucket=os.getenv("IOT_BUCKET", "iot_telemetry"),
        default_device=os.getenv("DEFAULT_DEVICE", "esp32-01"),
    )
