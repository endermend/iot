"""Сборка зависимостей и запуск выбранного режима IoT."""

import sys
from collections.abc import Sequence
from contextlib import closing

from iot.application.telemetry import TelemetryProcessor
from iot.domain.cooling import CoolingState
from iot.infrastructure.influx import InfluxTelemetryRepository
from iot.infrastructure.mqtt import create_mqtt_client, publishing_client
from iot.infrastructure.settings import Settings, load_settings
from iot.infrastructure.simulator import simulated_telemetry
from iot.presentation.mqtt import (
    publish_anomalies,
    publish_simulated_telemetry,
    register_worker_handlers,
)

WORKER_CLIENT_ID = "kOOha4chvHqpjCmkdDnLD1CHUN9f0ZE"
GENERATOR_CLIENT_ID = "UMb9DiL2vVhc2p1BbEqeMWoLJ5QG3Snn"
ANOMALY_CLIENT_ID = "B6dsSes82/eOJ9WHYDI54BOsuc6GxSjZ"


def run_worker(settings: Settings) -> None:
    """Запускает подписчика MQTT и закрывает хранилище после выхода из цикла."""
    client = create_mqtt_client(WORKER_CLIENT_ID)

    def publish_state(state: CoolingState) -> None:
        client.publish(settings.led_topic, state.value, qos=1, retain=True)

    with closing(InfluxTelemetryRepository(settings)) as repository:
        processor = TelemetryProcessor(repository, publish_state)
        register_worker_handlers(client, settings.weather_topic, settings.default_device, processor)
        client.connect(settings.broker, settings.port)
        try:
            client.loop_forever()
        except KeyboardInterrupt:
            print("\nЗавершение работы и сброс буфера...")
        finally:
            client.disconnect()


def run_generator(settings: Settings) -> None:
    """Публикует поток синтетических измерений в погодный топик."""
    print("Hello from generator!")
    with publishing_client(GENERATOR_CLIENT_ID, settings.broker, settings.port) as client:
        print(settings.weather_topic)
        publish_simulated_telemetry(client, settings.weather_topic, simulated_telemetry())


def run_anomaly_check(settings: Settings) -> None:
    """Публикует контрольные аномалии и завершает MQTT-сеанс."""
    with publishing_client(ANOMALY_CLIENT_ID, settings.broker, settings.port) as client:
        publish_anomalies(client, settings.weather_topic)


def main(argv: Sequence[str] | None = None) -> None:
    """Выбирает режим по первому аргументу, по умолчанию запускает worker."""
    args = sys.argv[1:] if argv is None else argv
    mode = args[0].upper() if args else ""
    runners = {"WORKER": run_worker, "GENERATOR": run_generator, "TEST": run_anomaly_check}
    run = runners.get(mode)
    if run is None:
        argument = args[0] if args else ""
        print(f"--> Режим не указан или не распознан ('{argument}'). Запуск WORKER по умолчанию...")
        run = run_worker
    else:
        print(f"--> Запуск приложения в режиме {mode}...")
    run(load_settings())


if __name__ == "__main__":
    main()
