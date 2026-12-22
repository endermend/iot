"""Связь MQTT-сообщений с типами и сценариями приложения."""

import json
import time
from collections.abc import Iterable

import paho.mqtt.client as mqtt
from paho.mqtt.properties import Properties
from paho.mqtt.reasoncodes import ReasonCode
from pydantic import BaseModel, Field, ValidationError

from iot.application.telemetry import TelemetryProcessor
from iot.domain.telemetry import Telemetry


class TelemetryContract(BaseModel):
    """Проверяет поля JSON-сообщения погодного датчика."""

    temp: float = Field(ge=-40.0, le=40)
    humidity: float = Field(ge=0, le=100)
    device_id: str


ANOMALY_PAYLOADS = (
    '{"temp": -999.0, "humidity": 50.0}',
    '{"temp": 22.0, "humidity": 150.0}',
    '{"temp": "ERROR", "humidity": 40.0}',
    '{"temp": 24.5, "hum',
)


def decode_telemetry(payload: bytes, default_device: str) -> Telemetry:
    """Валидирует JSON и подставляет device_id, если датчик его пропустил."""
    values = json.loads(payload)
    if isinstance(values, dict):
        values.setdefault("device_id", default_device)
    data = TelemetryContract.model_validate(values)
    return Telemetry(temperature=data.temp, humidity=data.humidity, device_id=data.device_id)


def register_worker_handlers(
    client: mqtt.Client,
    weather_topic: str,
    default_device: str,
    processor: TelemetryProcessor,
) -> None:
    """Подключает подписку и передаёт валидные сообщения обработчику."""

    def on_connect(
        connected_client: mqtt.Client,
        _userdata: object,
        _flags: mqtt.ConnectFlags,
        reason_code: ReasonCode,
        _properties: Properties | None,
    ) -> None:
        if reason_code.is_failure:
            print(f"[ERR] connect failed: {reason_code}")
            return
        print("[OK] MQTT connected")
        connected_client.subscribe(weather_topic)

    def on_message(_client: mqtt.Client, _userdata: object, message: mqtt.MQTTMessage) -> None:
        print(message.topic)
        if message.topic != weather_topic:
            return
        try:
            telemetry = decode_telemetry(message.payload, default_device)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            print(f"[DROP] Битый JSON: {error}")
            return
        except ValidationError as error:
            issue = error.errors()[0]
            print(f"[DROP] Валидация: {issue['loc']} {issue['msg']}")
            return

        student_id = message.topic.split("/")[1]
        processor.process(student_id, telemetry)
        print(f"[OK] {telemetry.temperature} C, {telemetry.humidity} %")

    client.on_connect = on_connect
    client.on_message = on_message


def publish_simulated_telemetry(
    client: mqtt.Client,
    weather_topic: str,
    samples: Iterable[Telemetry],
) -> None:
    """Преобразует синтетические измерения в тот же JSON, что присылают датчики."""
    for sample in samples:
        payload = json.dumps(
            {"temp": sample.temperature, "humidity": sample.humidity, "device_id": sample.device_id}
        )
        client.publish(weather_topic, payload=payload)


def publish_anomalies(client: mqtt.Client, weather_topic: str) -> None:
    """Отправляет четыре некорректных сообщения для ручной проверки worker."""
    for payload in ANOMALY_PAYLOADS:
        client.publish(weather_topic, payload).wait_for_publish()
        time.sleep(0.5)
