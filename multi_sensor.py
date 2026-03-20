"""
examples/multi_sensor.py
-------------------------
Multiple HC-SR04 sensors sharing one trigger line.
Each sensor has its own ECHO pin.
"""

import time
from hcsr04 import HCSR04, HCSR04_INVALID_RESULT, HCSR04_NO_TRIGGER, HCSR04_NO_ECHO

LABELS = ["Front", "Left", "Right"]

sensor = HCSR04(
    trigger_pin=5,
    echo_pin=[18, 19, 21],   # one echo pin per sensor
    temperature=22.0,
)

print("HC-SR04 multi-sensor demo. Press Ctrl-C to stop.\n")
print(f"{'Sensor':<8}  {'Distance':>10}")
print("-" * 22)

while True:
    distances = sensor.distance_cm()   # returns a list

    for label, d in zip(LABELS, distances):
        if d == HCSR04_NO_TRIGGER:
            reading = "no trigger"
        elif d == HCSR04_NO_ECHO:
            reading = "no echo"
        elif d == HCSR04_INVALID_RESULT:
            reading = "out of range"
        else:
            reading = f"{d:6.1f} cm"
        print(f"{label:<8}  {reading:>10}")

    print()
    time.sleep_ms(500)
