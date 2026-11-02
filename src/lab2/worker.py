import json
import time

import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import WriteOptions
from pydantic import BaseModel, Field, ValidationError

from src.iot.config import *


class TelemetryContract(BaseModel):
    temp: float = Field(ge=-40.0, le=40)
    humidity: float = Field(ge=0, le=100)
    device_id: str = DEFAULT_DEVICE

influx_client = InfluxDBClient(url=URL, token=TOKEN, org=ORG)
write_api = influx_client.write_api(
    write_options=WriteOptions(batch_size=10, flush_interval=2000)
)

def on_connect(client, userdata, flags, reason_code, properties=None):
    if not reason_code.is_failure:
        print("[OK] MQTT connected")
        client.subscribe(TOPIC)
    else:
        print(f"[ERR] connect failed: {reason_code}")

def on_message(client, userdata, msg):
    student_id = msg.topic.split("/")[1]
    try:
        data = TelemetryContract.model_validate(json.loads(msg.payload))
    except json.JSONDecodeError as e:
        print(f"[DROP] Битый JSON: {e}")
        return
    except ValidationError as e:
        err = e.errors()[0]
        print(f"[DROP] Валидация: {err['loc']} {err['msg']}")
        return

    point = (
        Point("weather_sensor")
        .tag("student_id", student_id)
        .tag("device_id", data.device_id)
        .field("temperature", data.temp)
        .field("humidity", data.humidity)
        .time(time.time_ns(), WritePrecision.NS)
    )
    write_api.write(bucket=BUCKET, org=ORG, record=point)
    print(f"[OK] {data.temp} C, {data.humidity} %")

if __name__ == "__main__":
    mqtt_client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id="kOOha4chvHqpjCmkdDnLD1CHUNo9f0ZE") # type: ignore[attr-defined, call-arg]
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    mqtt_client.connect(BROKER, PORT)

    try:
        mqtt_client.loop_forever()
    except KeyboardInterrupt:
        print("\nЗавершение работы и сброс буфера...")
    finally:
        write_api.close()
        influx_client.close()