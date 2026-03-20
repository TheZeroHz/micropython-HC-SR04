"""
hcsr04.py - MicroPython library for HC-SR04 ultrasonic distance sensor.
Ported from the Arduino HCSR04 library by Dirk Sarodnick (2020).
MicroPython port by thezerohz, 2024.

Supports single and multiple echo pins, interrupt-driven timing,
and distance measurement in m, mm, cm, in, ft, and yd.
"""

from machine import Pin, time_pulse_us
import time

# Sentinel values (mirroring the original C++ macros)
HCSR04_INVALID_RESULT = -1
HCSR04_NO_TRIGGER     = -2
HCSR04_NO_ECHO        = -3

# Speed of sound base constants (Cair ≈ 331.3 + 0.606·T  m/s)
_SOUND_BASE  = 331.3   # m/s at 0 °C
_SOUND_COEFF = 0.606   # m/s per °C


class HCSR04:
    """
    Driver for one or more HC-SR04 (or compatible) ultrasonic sensors.

    Parameters
    ----------
    trigger_pin : int
        GPIO number wired to the TRIG pin of the sensor(s).
    echo_pin : int or list/tuple of int
        GPIO number(s) wired to the ECHO pin(s).
    timeout_us : int
        Maximum wait time in microseconds (default 100 000 ≈ 100 ms,
        which covers ~17 m – well beyond the sensor's 4 m range).
    trigger_time_us : int
        Duration of the HIGH pulse on TRIG (default 10 µs, the minimum
        the HC-SR04 datasheet requires).
    trigger_wait_us : int
        Short LOW gap after the trigger pulse before listening (default 10 µs).
    temperature : float
        Ambient temperature in °C used to compute the speed of sound
        (default 19.307 °C, matching the original library).

    Examples
    --------
    Single sensor::

        from hcsr04 import HCSR04
        sensor = HCSR04(trigger_pin=5, echo_pin=18)
        print(sensor.distance_cm())

    Multiple sensors (one trigger, many echos)::

        sensor = HCSR04(trigger_pin=5, echo_pin=[18, 19, 21])
        print(sensor.distance_cm())   # list with one value per echo pin
    """

    # ------------------------------------------------------------------
    # Construction / teardown
    # ------------------------------------------------------------------

    def __init__(
        self,
        trigger_pin,
        echo_pin,
        timeout_us=100_000,
        trigger_time_us=10,
        trigger_wait_us=10,
        temperature=19.307,
    ):
        # Normalise echo_pin to a list
        if isinstance(echo_pin, (list, tuple)):
            echo_pins = list(echo_pin)
        else:
            echo_pins = [echo_pin]

        self._timeout_us      = timeout_us
        self._trigger_time_us = trigger_time_us
        self._trigger_wait_us = trigger_wait_us
        self._temperature     = temperature
        self._echo_count      = len(echo_pins)

        # Set up GPIO
        self._trig = Pin(trigger_pin, Pin.OUT)
        self._trig.off()

        self._echo_pins = [Pin(p, Pin.IN) for p in echo_pins]

    # ------------------------------------------------------------------
    # Public: temperature property
    # ------------------------------------------------------------------

    @property
    def temperature(self):
        """Ambient temperature in °C (affects speed-of-sound calculation)."""
        return self._temperature

    @temperature.setter
    def temperature(self, value):
        self._temperature = float(value)

    # ------------------------------------------------------------------
    # Core measurement – returns raw pulse durations in microseconds
    # ------------------------------------------------------------------

    def measure_microseconds(self):
        """
        Fire the ultrasonic burst and return a list of echo pulse
        durations (one per echo pin) in microseconds.

        Returns
        -------
        list of int
            Each element is either a positive duration (µs) or one of
            the sentinel constants:

            * ``HCSR04_INVALID_RESULT`` – timing arithmetic produced a
              non-positive number (shouldn't normally happen).
            * ``HCSR04_NO_TRIGGER``    – the echo pin never went HIGH
              within *timeout_us* (nothing triggered the sensor).
            * ``HCSR04_NO_ECHO``       – the echo went HIGH but never
              came back LOW (object too close / sensor locked up).
        """
        results = []

        # Guarantee the trigger line starts LOW
        self._trig.off()
        time.sleep_us(4)

        # Fire the trigger pulse
        self._trig.on()
        time.sleep_us(self._trigger_time_us)
        self._trig.off()
        time.sleep_us(self._trigger_wait_us)

        # Read each echo pin using MicroPython's built-in time_pulse_us.
        # time_pulse_us(pin, pulse_level, timeout_us) blocks until the
        # requested level is seen, then times it.  It returns -1 on
        # timeout (no rising edge) or -2 if the pin is already at that
        # level when called (which the original lib maps to NO_ECHO).
        for echo_pin in self._echo_pins:
            duration = time_pulse_us(echo_pin, 1, self._timeout_us)
            if duration == -2:
                # Pin was already HIGH → sensor still echoing previous burst
                results.append(HCSR04_NO_ECHO)
            elif duration < 0:
                # Timed out waiting for a rising edge
                results.append(HCSR04_NO_TRIGGER)
            elif duration == 0:
                results.append(HCSR04_INVALID_RESULT)
            else:
                results.append(duration)

        return results

    # ------------------------------------------------------------------
    # Internal helper – compute speed of sound for current temperature
    # ------------------------------------------------------------------

    def _speed_m_per_us(self):
        """Speed of sound in m/µs at the configured temperature."""
        return (_SOUND_BASE + _SOUND_COEFF * self._temperature) / 1_000_000

    # ------------------------------------------------------------------
    # Distance helpers – each applies range validation matching original
    # ------------------------------------------------------------------

    def _to_distances(self, unit_m_per_us, min_val, max_val):
        """
        Convert raw microsecond readings to physical distances.

        Parameters
        ----------
        unit_m_per_us : float
            Speed of sound expressed in *target units* per microsecond.
        min_val, max_val : float
            Valid sensor range in *target units* (1 cm … 400 cm equivalent).

        Returns
        -------
        list of float | int
            Distances (one per echo pin) or a sentinel on out-of-range /
            error readings.
        """
        times = self.measure_microseconds()
        out   = []
        for t in times:
            if t < 0:                      # sentinel passthrough
                out.append(t)
            else:
                dist = (t / 2.0) * unit_m_per_us
                if dist < min_val or dist > max_val:
                    out.append(HCSR04_INVALID_RESULT)
                else:
                    out.append(dist)
        return out

    # ------------------------------------------------------------------
    # Public distance measurement methods
    # ------------------------------------------------------------------

    def distance_m(self, temperature=None):
        """
        Measure distance in **metres**.

        Parameters
        ----------
        temperature : float, optional
            Override ambient temperature for this reading only.

        Returns
        -------
        list of float  – or a single float when only one echo pin is used.
        """
        t   = temperature if temperature is not None else self._temperature
        spd = (_SOUND_BASE + _SOUND_COEFF * t) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 0.01, 4.0)
        return results[0] if self._echo_count == 1 else results

    def distance_mm(self, temperature=None):
        """Measure distance in **millimetres** (valid range 10 – 4000 mm)."""
        t   = temperature if temperature is not None else self._temperature
        spd = ((_SOUND_BASE + _SOUND_COEFF * t) * 1_000) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 10, 4000)
        return results[0] if self._echo_count == 1 else results

    def distance_cm(self, temperature=None):
        """Measure distance in **centimetres** (valid range 1 – 400 cm)."""
        t   = temperature if temperature is not None else self._temperature
        spd = ((_SOUND_BASE + _SOUND_COEFF * t) * 100) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 1, 400)
        return results[0] if self._echo_count == 1 else results

    def distance_in(self, temperature=None):
        """Measure distance in **inches** (valid range ≈ 0.39 – 157.48 in)."""
        t   = temperature if temperature is not None else self._temperature
        spd = ((_SOUND_BASE + _SOUND_COEFF * t) * 39.37007874) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 0.3937, 157.480315)
        return results[0] if self._echo_count == 1 else results

    def distance_ft(self, temperature=None):
        """Measure distance in **feet** (valid range ≈ 0.033 – 13.12 ft)."""
        t   = temperature if temperature is not None else self._temperature
        spd = ((_SOUND_BASE + _SOUND_COEFF * t) * 3.28084) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 0.0328084, 13.12336)
        return results[0] if self._echo_count == 1 else results

    def distance_yd(self, temperature=None):
        """Measure distance in **yards** (valid range ≈ 0.011 – 4.37 yd)."""
        t   = temperature if temperature is not None else self._temperature
        spd = ((_SOUND_BASE + _SOUND_COEFF * t) / 0.9144) / 1_000_000
        results = self._to_distances_with_temp(t, spd, 0.01093613, 4.374453)
        return results[0] if self._echo_count == 1 else results

    # ------------------------------------------------------------------
    # Private: _to_distances_with_temp (avoids double-measuring)
    # ------------------------------------------------------------------

    def _to_distances_with_temp(self, temperature, spd, min_val, max_val):
        """
        Like _to_distances but re-uses a pre-computed speed value and
        captures *temperature* in the closure for clarity.
        """
        times = self.measure_microseconds()
        out   = []
        for t in times:
            if t < 0:
                out.append(t)
            else:
                dist = (t / 2.0) * spd
                if dist < min_val or dist > max_val:
                    out.append(HCSR04_INVALID_RESULT)
                else:
                    out.append(dist)
        return out

    # ------------------------------------------------------------------
    # Convenience / dunder
    # ------------------------------------------------------------------

    def __repr__(self):
        pins = [p for p in self._echo_pins]
        return (
            f"HCSR04(trigger={self._trig}, echo_pins={pins}, "
            f"timeout={self._timeout_us}µs, temp={self._temperature}°C)"
        )
