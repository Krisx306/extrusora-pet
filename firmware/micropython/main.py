from machine import Pin, ADC
import time
import gc
import math
import ujson


# ===== CONFIGURACION =====
WIFI_SSID = "BRUNO"
WIFI_PASSWORD = "SIMONLOLA"
SERVER_URL = "https://extrusora-pet.onrender.com/api/sensor"
INTERVALO_WEB = 3000
INTERVALO_SENSOR = 500

# ===== SENSOR NTC 100K (GPIO35, R_SERIE=4.7k) =====
R_SERIE = 4700.0
R0 = 100000.0
T0 = 298.15
BETA = 3950.0
VCC = 3.3
adc = ADC(Pin(35))
adc.atten(ADC.ATTN_11DB)

# ===== MOTOR - 2 RELES (GPIO32, GPIO33) =====
rele1 = Pin(32, Pin.OUT)
rele2 = Pin(33, Pin.OUT)
rele1.value(0)
rele2.value(0)

# ===== ESTADO =====
temperatura = 25.0
motor = False
wifi_ok = False


def leer_temperatura():
    try:
        total = 0
        for _ in range(8):
            total += adc.read_uv()
        v = (total / 8) / 1000000.0
        if v <= 0 or v >= VCC:
            return -1.0
        r_ntc = R_SERIE * v / (VCC - v)
        inv_t = (1.0 / T0) + (1.0 / BETA) * math.log(r_ntc / R0)
        return round((1.0 / inv_t) - 273.15, 1)
    except:
        return -1.0


def encender_motor():
    rele1.value(1)
    rele2.value(1)

def apagar_motor():
    rele1.value(0)
    rele2.value(0)


def conectar_wifi():
    global wifi_ok
    try:
        import network
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        if not wlan.isconnected():
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)
            for _ in range(40):
                if wlan.isconnected():
                    break
                time.sleep_ms(250)
        wifi_ok = wlan.isconnected()
    except:
        wifi_ok = False


def enviar_datos():
    global motor
    try:
        import network
        wlan = network.WLAN(network.STA_IF)
        if not wlan.isconnected():
            return
        import urequests
        gc.collect()
        payload = ujson.dumps({
            "temp": temperatura,
            "temp2": 25,
            "rpm": 0,
            "calentamiento1": False,
            "calentamiento2": False,
            "motor": motor,
            "temp_zona1": 180,
            "temp_zona2": 190,
            "velocidad_motor": 40,
            "wifi": True,
        })
        r = urequests.post(SERVER_URL, data=payload, headers={"Content-Type": "application/json"})
        if r.status_code == 200:
            resp = r.json()
            comandos = resp.get("commands", [])
            for cmd in comandos:
                accion = cmd.get("action")
                if accion == "set_motor":
                    motor = bool(cmd.get("value"))
                    if motor:
                        encender_motor()
                    else:
                        apagar_motor()
                elif accion == "emergency_stop":
                    motor = False
                    apagar_motor()
        r.close()
        del r
        gc.collect()
    except:
        gc.collect()


# ===== INICIO =====
print("Conectando WiFi...")
conectar_wifi()
print("WiFi:", "OK" if wifi_ok else "FALLO")

t_web = time.ticks_ms()
t_sensor = time.ticks_ms()

while True:
    if time.ticks_diff(time.ticks_ms(), t_sensor) >= INTERVALO_SENSOR:
        t_sensor = time.ticks_ms()
        lectura = leer_temperatura()
        if lectura >= 0:
            temperatura = lectura

    if time.ticks_diff(time.ticks_ms(), t_web) >= INTERVALO_WEB:
        t_web = time.ticks_ms()
        if wifi_ok:
            enviar_datos()

    time.sleep_ms(10)
