import time

import paho.mqtt.client as mqtt

from src.iot.config import *

BAD = [
    '{"temp": -999.0, "humidity": 50.0}',
    '{"temp": 22.0, "humidity": 150.0}',
    '{"temp": "ERROR", "humidity": 40.0}',
    '{"temp": 24.5, "hum',
]

c = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2, client_id="B6dsSes82/eOJ9WHYDI54BOsuc6GxSjZ") # type: ignore[attr-defined, call-arg]
c.connect(BROKER, PORT)
c.loop_start()
for p in BAD:
    c.publish(W_TOPIC, p).wait_for_publish()
    time.sleep(0.5)
c.loop_stop()
c.disconnect()