"""Данные принятой телеметрии."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Telemetry:
    """Показания одного устройства."""

    temperature: float
    humidity: float
    device_id: str
