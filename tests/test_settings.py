import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from iot.infrastructure.settings import Settings


class SettingsTests(unittest.TestCase):
    def test_defaults(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings(_env_file=None)
        self.assertEqual(settings.weather_topic, "fefu/undefined/undefined")
        self.assertEqual(settings.influx_url, "http://influxdb:8086")
        self.assertEqual(settings.port, 1883)

    def test_environment_overrides_dotenv_and_extra_keys_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            dotenv = Path(directory) / "settings"
            dotenv.write_text(
                "IOT_ORG=file\nIOT_STUDENT_ID=student\nIOT_TOPIC_WEATHER=weather\n"
                "IOT_USERNAME=ignored\nIOT_WORKER_PORT=\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"IOT_ORG": "environment"}, clear=True):
                settings = Settings(_env_file=dotenv)
        self.assertEqual(settings.weather_topic, "environment/student/weather")
        self.assertEqual(settings.port, 1883)

    def test_url_and_port_validation(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with patch.dict(os.environ, {"IOT_INFLUX_URL": "https://example.invalid:9999"}):
                settings = Settings(_env_file=None)
                self.assertEqual(settings.influx_url, "https://example.invalid:9999")
            for name, value in (
                ("IOT_WORKER_PORT", "invalid"),
                ("IOT_INFLUX_PORT", "0"),
                ("IOT_INFLUX_URL", "ftp://example.invalid"),
            ):
                with self.subTest(name=name), patch.dict(os.environ, {name: value}):
                    with self.assertRaises(ValidationError):
                        Settings(_env_file=None)

    def test_override_alias_pin_and_write_only_token(self) -> None:
        env = {
            "STUDENT_ID": "student",
            "OPERATOR_PIN": "0067",
            "IOT_ADMIN_TOKEN": "test-admin",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Settings(_env_file=None)
            self.assertEqual(settings.override_topic, "fefu/student/override")
            self.assertIsNotNone(settings.operator_pin)
            assert settings.operator_pin is not None
            self.assertEqual(settings.operator_pin.get_secret_value(), "0067")
            with self.assertRaisesRegex(ValueError, "INFLUX_WRITE_TOKEN"):
                _ = settings.token
            with patch.dict(os.environ, {"INFLUX_WRITE_TOKEN": "test-writer"}):
                self.assertEqual(Settings(_env_file=None).token, "test-writer")
            with patch.dict(os.environ, {"IOT_TOPIC_OVERRIDE": "undefined"}):
                with self.assertRaises(ValidationError):
                    Settings(_env_file=None)
