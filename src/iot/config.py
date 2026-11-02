import os

from dotenv import load_dotenv

load_dotenv()


BROKER = os.getenv("IOT_BROKER_URL", "broker.hivemq.com")
PORT = int(os.getenv("IOT_WORKER_PORT", "1883"))
TOPIC_PREF = f"{os.getenv("IOT_ORG", "fefu")}/{os.getenv("IOT_STUDENT_ID","undefined")}/"
W_TOPIC = TOPIC_PREF + os.getenv("IOT_TOPIC_WEATHER","undefined")
L_TOPIC = TOPIC_PREF + os.getenv("IOT_TOPIC_LED","undefined")
URL = f"http://influxdb:{os.getenv("IOT_INFLUX_PORT","8086")}"
TOKEN = os.getenv("IOT_ADMIN_TOKEN", "undefined")
ORG = os.getenv("IOT_ORG", "fefu")
BUCKET = os.getenv("IOT_BUCKET", "iot_telemetry")
DEFAULT_DEVICE = os.getenv("DEFAULT_DEVICE", "esp32-01")

__all__ = ["BROKER", "BUCKET", "DEFAULT_DEVICE", "L_TOPIC", "ORG", "PORT", "TOKEN", "URL", "W_TOPIC"]
