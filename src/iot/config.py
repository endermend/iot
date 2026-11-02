import os

from dotenv import load_dotenv

load_dotenv()


BROKER = os.getenv("IOT_BROKER_URL", "broker.hivemq.com")
PORT = int(os.getenv("IOT_WORKER_PORT", "1883"))
TOPIC = os.getenv("IOT_TOPIC_PATH", "fefu/undefined/weather")
URL = f"http://influxdb:{os.getenv("IOT_INFLUX_PORT","8086")}"
TOKEN = os.getenv("IOT_ADMIN_TOKEN", "undefined")
ORG = os.getenv("IOT_ORG", "fefu")
BUCKET = os.getenv("IOT_BUCKET", "iot_telemetry")
DEFAULT_DEVICE = os.getenv("DEFAULT_DEVICE", "esp32-01")

__all__ = ["BROKER", "BUCKET", "DEFAULT_DEVICE", "ORG", "PORT", "TOKEN", "TOPIC", "URL"]
