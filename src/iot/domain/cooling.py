"""Правило управления охлаждением с гистерезисом."""

from enum import StrEnum


class CoolingState(StrEnum):
    """Состояние исполнительного устройства."""

    ON = "ON"
    OFF = "OFF"


def next_cooling_state(temperature: float, current_state: CoolingState | None) -> CoolingState:
    """Переключить охлаждение вне порогов, внутри сохранить состояние или выбрать OFF."""
    if temperature > 0.0:
        return CoolingState.ON
    if temperature < -3.0:
        return CoolingState.OFF
    return current_state or CoolingState.OFF
