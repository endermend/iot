"""Генерация синтетической телеметрии."""

import math
import random
from collections.abc import Iterator

from faketelemetry import (
    CompositeGenerator,
    MultiChannelTelemetryGenerator,
    NoiseInjector,
    TelemetryGenerator,
    WaveformType,
)

from iot.domain.telemetry import Telemetry


def _fake_data(seed: int) -> CompositeGenerator:
    """Создать сигнал с гармониками и шумом."""
    rnd = random.Random(seed)
    scale = 0.2 + 1 + 1 + 1 / 3 + 1 / 5
    noise = NoiseInjector(noise_level=0.2 / scale, seed=seed)
    gen = TelemetryGenerator(
        WaveformType.SINE,
        frequency=0.1e-2,
        phase=rnd.random(),
        amplitude=1.0 / scale,
        noise_injector=noise,
        seed=seed,
    )
    fundamental = TelemetryGenerator(
        WaveformType.SINE,
        frequency=math.e / math.pi * 1e-4,
        phase=rnd.random(),
        amplitude=1.0 / scale,
        seed=seed,
    )
    harmonic3 = TelemetryGenerator(
        WaveformType.TRIANGLE,
        frequency=3.0e-2,
        phase=rnd.random(),
        amplitude=1 / 3 / scale,
        seed=seed,
    )
    harmonic5 = TelemetryGenerator(
        WaveformType.SINE,
        frequency=5.0e-2,
        phase=rnd.random(),
        amplitude=1 / 5 / scale,
        seed=seed,
    )
    return gen + fundamental + harmonic3 + harmonic5


def simulated_telemetry() -> Iterator[Telemetry]:
    """Выдавать поток синтетических погодных показаний."""
    # faketelemetry 0.4.1 использует generate_point() у каналов, включая CompositeGenerator.
    multi_gen = MultiChannelTelemetryGenerator([_fake_data(42), _fake_data(43)])  # type: ignore[list-item]
    for point in multi_gen.stream(1 / 10):
        temperature = -5 + point["0"][1] * 25
        humidity = 20 + point["1"][1] * 75
        humidity = math.exp(humidity) if humidity < 0e-5 else humidity + 1
        yield Telemetry(temperature=temperature, humidity=humidity, device_id="fake_telemetry")
