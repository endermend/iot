import json
import unittest
from types import SimpleNamespace

from pydantic import ValidationError

from iot.application.telemetry import TelemetryProcessor
from iot.domain.cooling import CoolingState
from iot.domain.telemetry import Telemetry
from iot.presentation.mqtt import decode_telemetry, register_worker_handlers


class Repository:
    def __init__(self, calls):
        self.calls = calls

    def write_weather(self, student_id, telemetry):
        self.calls.append(("weather", student_id, telemetry))

    def write_actuator_event(self, student_id, device_id, state):
        self.calls.append(("event", student_id, device_id, state))


class TelemetryTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.processor = TelemetryProcessor(
            Repository(self.calls), lambda state: self.calls.append(("publish", state))
        )

    def test_order_boundaries_and_devices(self):
        def process(device, temperature):
            self.processor.process("student", Telemetry(temperature, 50, device))

        process("a", 0)
        self.assertEqual(self.calls, [
            ("weather", "student", Telemetry(0, 50, "a")),
            ("publish", CoolingState.OFF),
            ("event", "student", "a", CoolingState.OFF),
        ])
        self.calls.clear()
        process("a", -3)
        self.assertEqual(len(self.calls), 1)
        process("a", 0.1)
        process("a", 0)
        process("a", -3)
        process("a", -3.1)
        process("b", -1)
        self.assertEqual([call for call in self.calls if call[0] == "publish"], [
            ("publish", CoolingState.ON),
            ("publish", CoolingState.OFF),
            ("publish", CoolingState.OFF),
        ])

    def test_decode_defaults_and_invalid_payloads(self):
        self.assertEqual(decode_telemetry(b'{"temp": 1, "humidity": 2}', "default"), Telemetry(1, 2, "default"))
        self.assertEqual(decode_telemetry(b'{"temp": 1, "humidity": 2, "device_id": ""}', "default").device_id, "")
        for payload in (b'{"temp": 41, "humidity": 2}', b'{"temp": 1, "humidity": 101}', b'{"temp": "bad", "humidity": 2}'):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                decode_telemetry(payload, "default")
        with self.assertRaises(json.JSONDecodeError):
            decode_telemetry(b'{', "default")

    def test_handler_accepts_valid_and_drops_invalid(self):
        client = SimpleNamespace()
        register_worker_handlers(client, "org/student/weather", "default", self.processor)
        for payload in (b'{', b'{"temp": 41, "humidity": 2}'):
            client.on_message(client, None, SimpleNamespace(topic="org/student/weather", payload=payload))
        self.assertEqual(self.calls, [])
        client.on_message(client, None, SimpleNamespace(topic="org/student/weather", payload=b'{"temp": 1, "humidity": 2}'))
        self.assertEqual(self.calls[0], ("weather", "student", Telemetry(1, 2, "default")))
        self.assertEqual(self.calls[1:], [("publish", CoolingState.ON), ("event", "student", "default", CoolingState.ON)])


if __name__ == "__main__":
    unittest.main()
