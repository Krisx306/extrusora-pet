import network
import gc
import time

wlan = network.WLAN(network.STA_IF)
conectado = False
envio_ok = False

SERVER = "https://extrusora-pet.onrender.com/api/sensor"


def conectar(ssid, password):
    global conectado
    wlan.active(True)
    if wlan.isconnected():
        conectado = True
        return
    wlan.connect(ssid, password)
    for _ in range(30):
        if wlan.isconnected():
            break
        time.sleep_ms(200)
    conectado = wlan.isconnected()


def enviar(temp, rpm):
    global conectado, envio_ok
    if not wlan.isconnected():
        conectado = False
        envio_ok = False
        return
    try:
        import urequests
        d = '{"temp":' + str(round(temp, 1)) + ',"rpm":' + str(round(rpm, 1)) + '}'
        r = urequests.post(SERVER, data=d, headers={"Content-Type": "application/json"})
        envio_ok = r.status_code == 200
        r.close()
        del r
    except:
        envio_ok = False
    gc.collect()
