"""Сборка зависимостей выбранного режима."""

from collections.abc import Callable, Iterator
from contextlib import closing

import paho.mqtt.client as mqtt
from dishka import Provider, Scope, provide

from iot.application.telemetry import TelemetryProcessor
from iot.domain.cooling import CoolingState
from iot.infrastructure.influx import InfluxTelemetryRepository
from iot.infrastructure.mqtt import create_mqtt_client, publishing_client
from iot.infrastructure.settings import Settings, load_settings
from iot.infrastructure.simulator import simulated_telemetry
from iot.presentation.bot import run_bot
from iot.presentation.mqtt import (
    publish_anomalies,
    publish_simulated_telemetry,
    register_worker_handlers,
)

WORKER_CLIENT_ID = "kOOha4chvHqpjCmkdDnLD1CHUN9f0ZE"
GENERATOR_CLIENT_ID = "UMb9DiL2vVhc2p1BbEqeMWoLJ5QG3Snn"
ANOMALY_CLIENT_ID = "B6dsSes82/eOJ9WHYDI54BOsuc6GxSjZ"
BOT_CLIENT_ID = "iot-telegram-bot"

Runner = Callable[[], None]


class SettingsProvider(Provider):
    """Загружает настройки при запросе зависимостей."""

    @provide(scope=Scope.APP)
    def settings(self) -> Settings:
        return load_settings()


class WorkerProvider(Provider):
    """Создаёт зависимости подписчика и освобождает хранилище."""

    @provide(scope=Scope.APP)
    def client(self) -> Iterator[mqtt.Client]:
        client = create_mqtt_client(WORKER_CLIENT_ID)
        try:
            yield client
        finally:
            client.disconnect()

    @provide(scope=Scope.APP)
    def repository(self, settings: Settings) -> Iterator[InfluxTelemetryRepository]:
        with closing(InfluxTelemetryRepository(settings)) as repository:
            yield repository

    @provide(scope=Scope.APP)
    def processor(
        self,
        repository: InfluxTelemetryRepository,
        client: mqtt.Client,
        settings: Settings,
    ) -> TelemetryProcessor:
        def publish_state(state: CoolingState) -> None:
            client.publish(settings.led_topic, state.value, qos=1, retain=True)

        return TelemetryProcessor(repository, publish_state)

    @provide(scope=Scope.APP)
    def runner(
        self,
        client: mqtt.Client,
        settings: Settings,
        processor: TelemetryProcessor,
    ) -> Runner:
        def run() -> None:
            pin = settings.operator_pin
            if pin is not None:
                settings.require_private_broker()
            register_worker_handlers(
                client,
                settings.weather_topic,
                settings.default_device,
                processor,
                override_topic=settings.override_topic,
                operator_pin=pin.get_secret_value() if pin is not None else None,
            )
            client.connect(settings.broker, settings.port)
            try:
                client.loop_forever()
            except KeyboardInterrupt:
                print("\nЗавершение работы и сброс буфера...")

        return run


class PublisherProvider(Provider):
    """Создаёт MQTT-сеанс и сценарий публикации."""

    def __init__(self, mode: str) -> None:
        super().__init__()
        self.mode = mode

    @provide(scope=Scope.APP)
    def client(self, settings: Settings) -> Iterator[mqtt.Client]:
        if self.mode == "GENERATOR":
            print("Hello from generator!")
        if self.mode == "BOT":
            settings.require_private_broker()
        client_id = {
            "GENERATOR": GENERATOR_CLIENT_ID,
            "TEST": ANOMALY_CLIENT_ID,
            "BOT": f"{BOT_CLIENT_ID}-{settings.org}-{settings.student_id}",
        }[self.mode]
        with publishing_client(client_id, settings.broker, settings.port) as client:
            yield client

    @provide(scope=Scope.APP)
    def runner(self, client: mqtt.Client, settings: Settings) -> Runner:
        def run() -> None:
            if self.mode == "GENERATOR":
                print(settings.weather_topic)
                publish_simulated_telemetry(client, settings.weather_topic, simulated_telemetry())
            elif self.mode == "BOT":
                run_bot(client, settings)
            else:
                publish_anomalies(client, settings.weather_topic)

        return run
