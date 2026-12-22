"""Обработка показаний и изменений состояния устройства."""

from collections.abc import Callable
from typing import Protocol

from iot.domain.cooling import CoolingState, next_cooling_state
from iot.domain.telemetry import Telemetry


class TelemetryRepository(Protocol):
    """Хранилище показаний и событий исполнительного устройства."""

    def write_weather(self, student_id: str, telemetry: Telemetry) -> None:
        """Сохранить принятое показание датчика."""
        ...

    def write_actuator_event(self, student_id: str, device_id: str, state: CoolingState, source: str) -> None:
        """Зафиксировать первоначальное состояние или переход устройства."""
        ...


class TelemetryProcessor:
    """Сохранять показания и публиковать изменения состояния."""

    def __init__(
        self,
        repository: TelemetryRepository,
        publish_state: Callable[[CoolingState], None],
    ) -> None:
        self.repository = repository
        self.publish_state = publish_state
        self._states: dict[str, CoolingState] = {}
        self._modes: dict[str, str] = {}
        self._temperatures: dict[str, float] = {}

    def process(self, student_id: str, telemetry: Telemetry) -> None:
        """Сохранить показание и отправить команду при первом состоянии или переходе."""
        self.repository.write_weather(student_id, telemetry)
        self._temperatures[telemetry.device_id] = telemetry.temperature
        if self._modes.get(telemetry.device_id, "AUTO") != "AUTO":
            return
        current_state = self._states.get(telemetry.device_id)
        state = next_cooling_state(telemetry.temperature, current_state)
        if state != current_state:
            self._states[telemetry.device_id] = state
            self.publish_state(state)
            self.repository.write_actuator_event(student_id, telemetry.device_id, state, "auto_hysteresis")

    def override(self, student_id: str, device_id: str, mode: str) -> None:
        """Применить режим и немедленно опубликовать принудительную команду."""
        self._modes[device_id] = mode
        current = self._states.get(device_id)
        if mode == "AUTO":
            temperature = self._temperatures.get(device_id)
            if temperature is None:
                return
            state = next_cooling_state(temperature, current)
        else:
            state = CoolingState.ON if mode == "FORCE_ON" else CoolingState.OFF
        if state != current or mode != "AUTO":
            self.publish_state(state)
        if state != current:
            self._states[device_id] = state
            self.repository.write_actuator_event(student_id, device_id, state, "manual_override")
