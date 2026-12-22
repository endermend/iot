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
        client.subscribe(W_TOPIC)
    else:
        print(f"[ERR] connect failed: {reason_code}")


T_HIGH, T_LOW = 0.0, -3.0
actuator_states: dict[str, str] = {}
def evaluate_cooling_rule(mqtt_clinet, write_api, student_id: str, device_id: str, temp: float):
    current_state = actuator_states.get(device_id, None)
    if temp > T_HIGH:
        next_state = "ON"
    elif temp < T_LOW:
        next_state = "OFF"
    else:
        next_state = current_state or "OFF"
    if next_state != current_state:
        actuator_states[device_id] = next_state
        mqtt_client.publish(L_TOPIC, next_state, qos=1, retain=True)
        led_val = 1 if next_state == "ON" else 0
        event_pt = (
            Point("actuator_events")
            .tag("student_id", student_id)
            .tag("device_id", device_id)
            .field("led_state", led_val)
        )
        write_api.write(bucket=BUCKET, org=ORG, record=event_pt)


def on_message(client: mqtt.Client, userdata, msg: mqtt.MQTTMessage):
    student_id = msg.topic.split("/")[1]
    print(msg.topic)
    if msg.topic != W_TOPIC:
        return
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

    evaluate_cooling_rule(client, write_api, student_id, data.device_id, data.temp)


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