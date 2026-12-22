import unittest
from unittest.mock import patch

from influxdb_client import WritePrecision

from iot.domain.cooling import CoolingState
from iot.infrastructure.influx import InfluxTelemetryRepository
from iot.infrastructure.settings import Settings


class InfluxTelemetryRepositoryTests(unittest.TestCase):
    @patch("iot.infrastructure.influx.time.time_ns", side_effect=[100, 100, 99])
    @patch("iot.infrastructure.influx.InfluxDBClient")
    def test_actuator_events_keep_distinct_nanosecond_timestamps(self, client, clock):
        settings = Settings(
            broker="broker", port=1883, weather_topic="weather", led_topic="led",
            influx_url="http://influx.invalid", token="dummy", org="org",
            bucket="bucket", default_device="device",
        )
        repository = InfluxTelemetryRepository(settings)

        for state in (CoolingState.OFF, CoolingState.ON, CoolingState.OFF):
            repository.write_actuator_event("student", "device", state)

        writes = client.return_value.write_api.return_value.write.call_args_list
        self.assertEqual(len(writes), 3)
        for call, value, timestamp in zip(writes, (0, 1, 0), (100, 101, 102)):
            self.assertEqual(call.kwargs["bucket"], "bucket")
            self.assertEqual(call.kwargs["org"], "org")
            point = call.kwargs["record"]
            self.assertEqual(point.write_precision, WritePrecision.NS)
            self.assertEqual(
                point.to_line_protocol(),
                f"actuator_events,device_id=device,student_id=student led_state={value}i {timestamp}",
            )
        self.assertEqual(clock.call_count, 3)


if __name__ == "__main__":
    unittest.main()
