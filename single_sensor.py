"""
examples/single_sensor.py
--------------------------
Basic single HC-SR04 sensor example.
Adjust trigger_pin and echo_pin to match your wiring.
"""

import time
from hcsr04 import HCSR04, HCSR04_INVALID_RESULT, HCSR04_NO_TRIGGER, HCSR04_NO_ECHO

# ── Configure pins ──────────────────────────────────────────────────────────
# ESP32 example: TRIG → GPIO5, ECHO → GPIO18
# Pico example:  TRIG → GP15, ECHO → GP14
sensor = HCSR04(
    trigger_pin=5,
    echo_pin=18,
    temperature=22.0,   # ambient temperature in °C
)

# ── Continuous measurement loop ──────────────────────────────────────────────
print("HC-SR04 single-sensor demo. Press Ctrl-C to stop.\n")

while True:
    cm = sensor.distance_cm()

    if cm == HCSR04_NO_TRIGGER:
        print("No trigger – check TRIG wiring")
    elif cm == HCSR04_NO_ECHO:
        print("No echo – object too close or sensor locked")
    elif cm == HCSR04_INVALID_RESULT:
        print("Out of range (valid: 1 – 400 cm)")
    else:
        print(f"{cm:6.1f} cm  |  {cm / 100:.3f} m")

    time.sleep_ms(250)
