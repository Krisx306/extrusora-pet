from machine import Pin, ADC
import math

_TEMP_PIN = 35
_R_SERIE = 4700.0
_R0 = 100000.0
_T0 = 298.15
_BETA = 3950.0
_VCC = 3.3

_adc_temp = ADC(Pin(_TEMP_PIN))
_adc_temp.atten(ADC.ATTN_11DB)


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
