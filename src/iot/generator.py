import json
import math
import random

import paho.mqtt.client as mqtt
from faketelemetry import (
    MultiChannelTelemetryGenerator,
    NoiseInjector,
    TelemetryGenerator,
    WaveformType,
)

from .config import *


def fake_data(seed: int | None = None):
    rnd = random.Random(seed)

    scale = 0.2 + 1 + 1 + 1/3 + 1/5

    noise = NoiseInjector(noise_level=0.2/scale, seed=seed)
    gen = TelemetryGenerator(WaveformType.SINE,frequency=0.1e-2, phase = rnd.random(), amplitude=1.0/scale, noise_injector=noise, seed=seed)
    fundamental = TelemetryGenerator(WaveformType.SINE, frequency=math.e / math.pi*1e-4, phase = rnd.random(), amplitude=1.0/scale, seed=seed)
    harmonic3 = TelemetryGenerator(WaveformType.TRIANGLE, frequency=3.0e-2, phase = rnd.random(), amplitude=1/3/scale, seed=seed)
    harmonic5 = TelemetryGenerator(WaveformType.SINE, frequency=5.0e-2, phase = rnd.random(), amplitude=1/5/scale, seed=seed)
    signal = gen+fundamental+harmonic3+harmonic5

    return signal

def main() -> None:
    print("Hello from generator!")

    c = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id="UMb9DiL2vVhc2p1BbEqeMWoLJ5QG3Snn") # type: ignore[attr-defined, call-arg]
    c.connect(BROKER, PORT)
    c.loop_start()
    temp_gen = fake_data(42)
    humi_gen = fake_data(43)
    multi_gen = MultiChannelTelemetryGenerator([temp_gen, humi_gen])
    print(W_TOPIC)
    for p in multi_gen.stream(1/10):
        temp_val = p['0'][1]
        humi_val = p['1'][1]
        temp_val = -5 + temp_val * 25
        humi_val = 20 + humi_val * 75
        humi_val = math.exp(humi_val) if humi_val < 0e-5 else humi_val + 1
        c.publish(
            W_TOPIC,
            payload=json.dumps({"temp": temp_val, "humidity": humi_val, "device_id": "fake_telemetry"}),
        )
    c.loop_stop()
    c.disconnect()

if __name__ == "__main__":
    main()