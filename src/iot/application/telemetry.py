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

    def write_actuator_event(self, student_id: str, device_id: str, state: CoolingState) -> None:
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

    def process(self, student_id: str, telemetry: Telemetry) -> None:
        """Сохранить показание и отправить команду при первом состоянии или переходе."""
        self.repository.write_weather(student_id, telemetry)
        current_state = self._states.get(telemetry.device_id)
        state = next_cooling_state(telemetry.temperature, current_state)
        if state != current_state:
            self._states[telemetry.device_id] = state
            self.publish_state(state)
            self.repository.write_actuator_event(student_id, telemetry.device_id, state)
