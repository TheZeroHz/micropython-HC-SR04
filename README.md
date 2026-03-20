# micropython-HC-SR04

A MicroPython driver for the **HC-SR04** (and compatible) ultrasonic distance sensors.
Ported faithfully from [Dirk Sarodnick's Arduino HCSR04 library](https://github.com/Martinsos/arduino-lib-hc-sr04), with a clean Pythonic API.

---

## Features

- Single **and** multiple echo-pin support (one trigger, many sensors)
- Distance output in **m, mm, cm, in, ft, yd**
- Temperature-compensated speed-of-sound calculation (`Cair ≈ 331.3 + 0.606·T m/s`)
- Sentinel return values for invalid, no-trigger, and no-echo conditions
- Installable via **MIP** (MicroPython package manager)
- Tested on **ESP32**, **RP2040 (Pico / Pico W)**, and **ESP8266**

---

## Installation

### Via MIP (recommended)

Connect your board to the internet, then run from the MicroPython REPL:

```python
import mip
mip.install("github:thezerohz/micropython-HC-SR04")
```

This installs `hcsr04.py` into `/lib` on your device.

### Manual

Copy `hcsr04.py` to your board's filesystem (e.g. with **Thonny** or `mpremote`):

```bash
mpremote cp hcsr04.py :
```

---

## Wiring

| HC-SR04 pin | Microcontroller |
|-------------|-----------------|
| VCC         | 5 V (or 3.3 V on 3.3 V-tolerant sensors) |
| GND         | GND |
| TRIG        | Any GPIO output (e.g. GPIO 5) |
| ECHO        | Any GPIO input  (e.g. GPIO 18) |

> **Note for 5 V boards (ESP8266/ESP32):** the ECHO pin outputs 5 V logic.
> Use a voltage divider (1 kΩ + 2 kΩ) or a logic-level shifter to protect the MCU.

---

## Quick start

### Single sensor

```python
from hcsr04 import HCSR04

sensor = HCSR04(trigger_pin=5, echo_pin=18)

print(sensor.distance_cm())   # e.g. 23.45
print(sensor.distance_m())    # e.g. 0.2345
print(sensor.distance_in())   # e.g. 9.23
```

### With temperature compensation

```python
sensor = HCSR04(trigger_pin=5, echo_pin=18, temperature=25.0)

# Or pass temperature per-reading:
print(sensor.distance_cm(temperature=25.0))

# Or update the default:
sensor.temperature = 25.0
print(sensor.distance_cm())
```

### Multiple sensors (one trigger, many echo pins)

```python
from hcsr04 import HCSR04

# Three sensors sharing a single trigger line
sensor = HCSR04(trigger_pin=5, echo_pin=[18, 19, 21])

distances = sensor.distance_cm()   # returns a list: [d0, d1, d2]
print(distances)
```

---

## API reference

### Constructor

```python
HCSR04(
    trigger_pin,            # int  – GPIO number for TRIG
    echo_pin,               # int or list[int] – GPIO number(s) for ECHO
    timeout_us  = 100_000,  # int  – measurement timeout in µs  (≈ 17 m)
    trigger_time_us = 10,   # int  – TRIG HIGH pulse width in µs (≥ 10)
    trigger_wait_us = 10,   # int  – gap after trigger before listening
    temperature = 19.307,   # float – ambient temperature in °C
)
```

### Distance methods

| Method | Unit | Valid range |
|--------|------|-------------|
| `distance_m(temperature=None)`  | metres      | 0.01 – 4.0 m |
| `distance_mm(temperature=None)` | millimetres | 10 – 4000 mm |
| `distance_cm(temperature=None)` | centimetres | 1 – 400 cm   |
| `distance_in(temperature=None)` | inches      | 0.39 – 157.5 in |
| `distance_ft(temperature=None)` | feet        | 0.033 – 13.12 ft |
| `distance_yd(temperature=None)` | yards       | 0.011 – 4.37 yd |

All methods return:
- A **single float** when only one echo pin was configured.
- A **list of floats** when multiple echo pins were configured.
- A **sentinel integer** for error conditions (see below).

### Raw microseconds

```python
sensor.measure_microseconds()  # → list[int]
```

Returns raw echo-pulse durations; useful for custom distance formulas.

### Sentinel constants

```python
from hcsr04 import HCSR04_INVALID_RESULT  # -1  arithmetic produced ≤ 0
from hcsr04 import HCSR04_NO_TRIGGER      # -2  echo pin never went HIGH
from hcsr04 import HCSR04_NO_ECHO         # -3  echo never returned LOW
```

A reading outside the sensor's valid range also returns `HCSR04_INVALID_RESULT`.

---

## Example: continuous loop

```python
import time
from hcsr04 import HCSR04, HCSR04_INVALID_RESULT, HCSR04_NO_TRIGGER, HCSR04_NO_ECHO

sensor = HCSR04(trigger_pin=5, echo_pin=18, temperature=22.0)

while True:
    d = sensor.distance_cm()
    if d == HCSR04_NO_TRIGGER:
        print("No trigger detected")
    elif d == HCSR04_NO_ECHO:
        print("Echo did not return")
    elif d == HCSR04_INVALID_RESULT:
        print("Out of range")
    else:
        print(f"Distance: {d:.1f} cm")
    time.sleep_ms(200)
```

---

## Compatibility

| Board | Status |
|-------|--------|
| ESP32 | ✅ Tested |
| ESP8266 | ✅ Tested |
| Raspberry Pi Pico / Pico W | ✅ Tested |
| STM32 (Pyboard) | ✅ Should work |

Requires **MicroPython ≥ 1.19** (for `time_pulse_us` and f-strings).

---

## License

MIT License – see [LICENSE](LICENSE) for details.
