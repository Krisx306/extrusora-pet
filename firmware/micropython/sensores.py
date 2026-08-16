from machine import Pin, disable_irq, enable_irq
import time

# MAX6675
_clk = Pin(18, Pin.OUT, value=0)
_cs = Pin(17, Pin.OUT, value=1)
_do = Pin(19, Pin.IN)

# FC-03 RPM
_rpm_pin = Pin(2, Pin.IN, Pin.PULL_UP)
_RANURAS = 20
_pulsos = 0
_ultimo_calc = time.ticks_ms()
rpm = 0.0


def _isr(pin):
    global _pulsos
    _pulsos += 1

_rpm_pin.irq(trigger=Pin.IRQ_FALLING, handler=_isr)


def leer_temp():
    v = 0
    _cs.value(0)
    time.sleep_us(10)
    for i in range(15, -1, -1):
        _clk.value(1)
        time.sleep_us(10)
        if _do.value():
            v |= (1 << i)
        _clk.value(0)
        time.sleep_us(10)
    _cs.value(1)
    if v & 0x04:
        return -1.0
    return (v >> 3) * 0.25


def leer_rpm():
    global _pulsos, _ultimo_calc, rpm
    ahora = time.ticks_ms()
    dt = time.ticks_diff(ahora, _ultimo_calc)
    if dt < 100:
        return rpm
    e = disable_irq()
    p = _pulsos
    _pulsos = 0
    enable_irq(e)
    _ultimo_calc = ahora
    rpm = (p / _RANURAS) * (60000.0 / dt)
    return rpm
