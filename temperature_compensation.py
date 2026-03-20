"""
examples/temperature_compensation.py
--------------------------------------
Demonstrates how ambient temperature affects measurement accuracy
and how to use per-reading temperature overrides.

Pairs well with a DHT22 or DS18x20 temperature sensor for real
temperature data.
"""

import time
from hcsr04 import HCSR04

sensor = HCSR04(trigger_pin=5, echo_pin=18)

# Simulate a temperature sweep to show the effect on readings
print("Effect of temperature on speed-of-sound correction\n")
print(f"{'Temp (°C)':>12}  {'Raw µs':>8}  {'Distance (cm)':>14}")
print("-" * 40)

for temp in [0, 10, 20, 25, 30, 40]:
    us = sensor.measure_microseconds()
    cm = sensor.distance_cm(temperature=temp)
    print(f"{temp:>12.1f}  {str(us[0]):>8}  {str(cm):>14}")
    time.sleep_ms(300)

# ── Dynamic temperature update ───────────────────────────────────────────────
print("\nRunning with dynamic temperature (e.g. from a DHT22):\n")

# In a real project you would read temperature from a sensor here.
# This example just cycles through values.
for temp in [18.5, 19.0, 22.3, 24.7]:
    sensor.temperature = temp          # update default temperature
    d = sensor.distance_cm()
    print(f"T={temp}°C  →  {d} cm")
    time.sleep_ms(300)
