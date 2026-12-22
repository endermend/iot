"""Сохранение телеметрии и событий в InfluxDB."""

import time

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import WriteOptions

from iot.domain.cooling import CoolingState
from iot.domain.telemetry import Telemetry
from iot.infrastructure.settings import Settings


class InfluxTelemetryRepository:
    """Записывает показания и изменения состояния устройства."""

    def __init__(self, settings: Settings) -> None:
        """Создать клиент и пакетный API записи."""
        self.settings = settings
        self.client = InfluxDBClient(url=settings.influx_url, token=settings.token, org=settings.org)
        self.write_api = self.client.write_api(
            write_options=WriteOptions(batch_size=10, flush_interval=2000)
        )
        self._last_actuator_event_ns = 0

    def write_weather(self, student_id: str, telemetry: Telemetry) -> None:
        """Записать погодные показания с временем приёма."""
        point = (
            Point("weather_sensor")
            .tag("student_id", student_id)
            .tag("device_id", telemetry.device_id)
            .field("temperature", telemetry.temperature)
            .field("humidity", telemetry.humidity)
            .time(time.time_ns(), WritePrecision.NS)
        )
        self.write_api.write(bucket=self.settings.bucket, org=self.settings.org, record=point)

    def write_actuator_event(self, student_id: str, device_id: str, state: CoolingState, source: str = "auto_hysteresis") -> None:
        """Записать изменение состояния с отдельной наносекундной меткой."""
        # События с одинаковыми тегами и меткой времени сливаются в InfluxDB.
        timestamp_ns = max(time.time_ns(), self._last_actuator_event_ns + 1)
        self._last_actuator_event_ns = timestamp_ns
        point = (
            Point("actuator_events")
            .tag("student_id", student_id)
            .tag("device_id", device_id)
            .tag("source", source)
            .field("led_state", 1 if state == CoolingState.ON else 0)
            .time(timestamp_ns, WritePrecision.NS)
        )
        self.write_api.write(bucket=self.settings.bucket, org=self.settings.org, record=point)

    def close(self) -> None:
        """Завершить пакетную запись и закрыть клиент."""
        try:
            self.write_api.close()
        finally:
            self.client.close()
