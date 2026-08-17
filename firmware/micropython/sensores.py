from machine import Pin, ADC, disable_irq, enable_irq
import time
import math

# Termistor NTC 100K (zona 1) - divisor de voltaje
# 3.3V --[R_SERIE 4.7k]--+--[NTC 100K]-- GND
#                        |
#                    GPIO35 (ADC1)
# Ninguno de los pines antiguos del MAX6675 (16/17/23) tiene ADC,
# por eso se usa GPIO35, que si es un pin ADC1 libre.
_TEMP_PIN = 35
_R_SERIE = 4700.0      # resistencia pull-up del divisor (ohm)
_R0 = 100000.0         # resistencia nominal del NTC a 25 C (ohm)
_T0 = 298.15           # 25 C en Kelvin
_BETA = 3950.0         # coeficiente Beta del termistor
_VCC = 3.3

_adc_temp = ADC(Pin(_TEMP_PIN))
_adc_temp.atten(ADC.ATTN_11DB)

# FC-03 RPM (GPIO34: solo entrada, sin resistencia pull interna)
_rpm_pin = Pin(34, Pin.IN)
_RANURAS = 20
_pulsos = 0
_ultimo_calc = time.ticks_ms()
rpm = 0.0


def _isr(pin):
    global _pulsos
    _pulsos += 1

_rpm_pin.irq(trigger=Pin.IRQ_FALLING, handler=_isr)


def leer_temp():
    try:
        total_uv = 0
        for _ in range(8):
            total_uv += _adc_temp.read_uv()
        v = (total_uv / 8) / 1000000.0
        if v <= 0 or v >= _VCC:
            return -1.0
        r_ntc = _R_SERIE * v / (_VCC - v)
        inv_t = (1.0 / _T0) + (1.0 / _BETA) * math.log(r_ntc / _R0)
        return (1.0 / inv_t) - 273.15
    except:
        return -1.0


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
