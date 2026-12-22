"""Создание MQTT-клиента."""

from collections.abc import Generator
from contextlib import contextmanager

import paho.mqtt.client as mqtt


def create_mqtt_client(client_id: str) -> mqtt.Client:
    """Создать клиент с версией интерфейса обратных вызовов 2."""
    return mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)


@contextmanager
def publishing_client(client_id: str, broker: str, port: int) -> Generator[mqtt.Client]:
    """Подключить клиент для публикации и освободить его после работы."""
    client = create_mqtt_client(client_id)
    client.connect(broker, port)
    try:
        client.loop_start()
        try:
            yield client
        finally:
            client.loop_stop()
    finally:
        client.disconnect()
