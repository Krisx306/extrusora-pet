from machine import Pin, I2C
import ssd1306
import sensores
import time
import gc
import ujson


WIFI_SSID = "BRUNO"
WIFI_PASSWORD = "SIMONLOLA"
SERVER_URL = "https://extrusora-pet.onrender.com/api/sensor"

TEMP_MIN = 50
TEMP_MAX = 280


# OLED SSD1306 128x64
SDA_PIN = 21
SCL_PIN = 22
i2c = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=100000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3C)


# ENCODER HW-040
ENC_CLK = Pin(18, Pin.IN, Pin.PULL_UP)
ENC_DT = Pin(19, Pin.IN, Pin.PULL_UP)
ENC_SW = Pin(5, Pin.IN, Pin.PULL_UP)


# MOTOR - 2 RELES (ambos se activan juntos)
RELE_MOTOR_1 = Pin(32, Pin.OUT)
RELE_MOTOR_2 = Pin(33, Pin.OUT)
RELE_ON = 1
RELE_OFF = 0


# APAGAR TODO AL ARRANCAR
RELE_MOTOR_1.value(RELE_OFF)
RELE_MOTOR_2.value(RELE_OFF)


# PARAMETROS
temp_zona1 = 180
temp_zona2 = 190
velocidad_motor = 40

temp_actual1 = 25
temp_actual2 = 25
rpm_actual = 0.0

calentamiento1 = False
calentamiento2 = False
motor = False
wifi_ok = False
web_ok = False


# MENUS
menu_principal = ["CONFIGURACION", "CALENTAMIENTO", "MOTOR", "ESTADO"]
menu_config = ["TEMP ZONA 1", "TEMP ZONA 2", "VELOCIDAD"]

pantalla = "inicio"
seleccion = 0
ultimo_clk = ENC_CLK.value()
ultimo_boton = 1
TIEMPO_BACK = 1000


# WIFI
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
        gc.collect()
    except:
        wifi_ok = False


def enviar_web():
    global web_ok
    try:
        import network
        wlan = network.WLAN(network.STA_IF)
        if not wlan.isconnected():
            return
        import urequests
        gc.collect()
        payload = ujson.dumps({
            "temp": temp_actual1,
            "temp2": temp_actual2,
            "rpm": rpm_actual,
            "calentamiento1": calentamiento1,
            "calentamiento2": calentamiento2,
            "motor": motor,
            "temp_zona1": temp_zona1,
            "temp_zona2": temp_zona2,
            "velocidad_motor": velocidad_motor,
            "wifi": wifi_ok,
        })
        r = urequests.post(SERVER_URL, data=payload, headers={"Content-Type": "application/json"})
        web_ok = r.status_code == 200
        respuesta = r.json()
        r.close()
        del r
        gc.collect()
        if web_ok:
            comandos = respuesta.get("commands", [])
            if comandos:
                procesar_comandos(comandos)
    except:
        web_ok = False
        gc.collect()


# PROCESAR COMANDOS DESDE LA WEB
def procesar_comandos(comandos):
    global temp_zona1, temp_zona2, velocidad_motor
    global calentamiento1, calentamiento2, motor

    for cmd in comandos:
        accion = cmd.get("action")

        if accion == "set_calentamiento1":
            calentamiento1 = bool(cmd.get("value"))

        elif accion == "set_calentamiento2":
            calentamiento2 = bool(cmd.get("value"))

        elif accion == "set_motor":
            motor = bool(cmd.get("value"))
            if motor:
                encender_motor()
            else:
                apagar_motor()

        elif accion == "set_temp_zona1":
            val = int(cmd.get("value", temp_zona1))
            temp_zona1 = max(TEMP_MIN, min(TEMP_MAX, val))

        elif accion == "set_temp_zona2":
            val = int(cmd.get("value", temp_zona2))
            temp_zona2 = max(TEMP_MIN, min(TEMP_MAX, val))

        elif accion == "set_velocidad":
            val = int(cmd.get("value", velocidad_motor))
            velocidad_motor = max(0, min(100, val))

        elif accion == "emergency_stop":
            calentamiento1 = False
            calentamiento2 = False
            motor = False
            apagar_motor()

    refrescar_pantalla_actual()


# FUNCIONES OLED
def limpiar():
    oled.fill(0)

def mostrar(texto, x, y):
    oled.text(texto, x, y)

def icono_wifi():
    if wifi_ok and web_ok:
        oled.text("W", 120, 0)
    elif wifi_ok:
        oled.text("w", 120, 0)


# PANTALLAS
def mostrar_inicio():
    limpiar()
    mostrar("EXTRUSORA PET", 16, 5)
    mostrar("----------------", 0, 18)
    mostrar("SISTEMA LISTO", 20, 32)
    mostrar("PULSAR CONTINUAR", 0, 50)
    oled.show()

def mostrar_menu():
    limpiar()
    mostrar("EXTRUSORA PET", 8, 0)
    icono_wifi()
    mostrar("----------------", 0, 10)
    for i in range(len(menu_principal)):
        y = 20 + (i * 9)
        if i == seleccion:
            mostrar(">", 0, y)
        mostrar(menu_principal[i], 9, y)
    oled.show()

def mostrar_config():
    limpiar()
    mostrar("CONFIGURACION", 8, 0)
    icono_wifi()
    mostrar("----------------", 0, 10)
    for i in range(len(menu_config)):
        y = 20 + (i * 9)
        if i == seleccion:
            mostrar(">", 0, y)
        mostrar(menu_config[i], 9, y)
    oled.show()

def mostrar_temp1():
    limpiar()
    mostrar("TEMP ZONA 1", 16, 0)
    mostrar("----------------", 0, 10)
    mostrar("OBJETIVO:", 8, 22)
    mostrar(str(temp_zona1) + " C", 80, 22)
    mostrar("GIRAR CAMBIAR", 8, 40)
    mostrar("PULSAR GUARDAR", 0, 54)
    oled.show()

def mostrar_temp2():
    limpiar()
    mostrar("TEMP ZONA 2", 16, 0)
    mostrar("----------------", 0, 10)
    mostrar("OBJETIVO:", 8, 22)
    mostrar(str(temp_zona2) + " C", 80, 22)
    mostrar("GIRAR CAMBIAR", 8, 40)
    mostrar("PULSAR GUARDAR", 0, 54)
    oled.show()

def mostrar_velocidad():
    limpiar()
    mostrar("VELOCIDAD MOTOR", 0, 0)
    mostrar("----------------", 0, 10)
    mostrar("VELOCIDAD:", 4, 22)
    mostrar(str(velocidad_motor) + " %", 80, 22)
    mostrar("GIRAR CAMBIAR", 8, 40)
    mostrar("PULSAR GUARDAR", 0, 54)
    oled.show()

def mostrar_calentamiento():
    limpiar()
    mostrar("CALENTAMIENTO", 8, 0)
    mostrar("----------------", 0, 10)
    if seleccion == 0:
        mostrar(">", 0, 21)
    mostrar("Z1:" + str(int(temp_actual1)) + "/" + str(temp_zona1), 9, 21)
    mostrar("ON" if calentamiento1 else "OFF", 104, 21)
    if seleccion == 1:
        mostrar(">", 0, 32)
    mostrar("Z2:" + str(int(temp_actual2)) + "/" + str(temp_zona2), 9, 32)
    mostrar("ON" if calentamiento2 else "OFF", 104, 32)
    mostrar("GIRAR: ZONA", 8, 44)
    mostrar("PULSAR: ON/OFF", 0, 54)
    oled.show()

def mostrar_motor():
    limpiar()
    mostrar("MOTOR", 40, 0)
    mostrar("----------------", 0, 10)
    mostrar("VELOCIDAD:", 4, 20)
    mostrar(str(velocidad_motor) + " %", 88, 20)
    if motor:
        mostrar("MOTOR: ON", 30, 35)
        mostrar("PULSAR PARAR", 8, 54)
    else:
        mostrar("MOTOR: OFF", 27, 35)
        mostrar("PULSAR ARRANCAR", 0, 54)
    oled.show()

def mostrar_estado():
    limpiar()
    mostrar("ESTADO SISTEMA", 0, 0)
    icono_wifi()
    mostrar("----------------", 0, 10)
    mostrar("Z1:" + ("ON " if calentamiento1 else "OFF"), 0, 20)
    mostrar("Z2:" + ("ON " if calentamiento2 else "OFF"), 68, 20)
    mostrar("MOTOR: " + ("ON" if motor else "OFF"), 0, 29)
    mostrar("T1: " + str(int(temp_actual1)) + " C", 0, 38)
    mostrar("T2: " + str(int(temp_actual2)) + " C", 0, 47)
    oled.show()

def refrescar_pantalla_actual():
    if pantalla == "menu":
        mostrar_menu()
    elif pantalla == "config":
        mostrar_config()
    elif pantalla == "temp1":
        mostrar_temp1()
    elif pantalla == "temp2":
        mostrar_temp2()
    elif pantalla == "velocidad":
        mostrar_velocidad()
    elif pantalla == "calentamiento":
        mostrar_calentamiento()
    elif pantalla == "motor":
        mostrar_motor()
    elif pantalla == "estado":
        mostrar_estado()


# CONTROL DEL MOTOR (2 reles juntos)
def encender_motor():
    RELE_MOTOR_1.value(RELE_ON)
    RELE_MOTOR_2.value(RELE_ON)

def apagar_motor():
    RELE_MOTOR_1.value(RELE_OFF)
    RELE_MOTOR_2.value(RELE_OFF)


# ENCODER
def leer_encoder():
    global ultimo_clk
    clk_actual = ENC_CLK.value()
    movimiento = 0
    if clk_actual != ultimo_clk:
        if clk_actual == 1:
            if ENC_DT.value() != clk_actual:
                movimiento = 1
            else:
                movimiento = -1
        ultimo_clk = clk_actual
    return movimiento

def leer_boton_encoder():
    global ultimo_boton
    if ENC_SW.value() == 0 and ultimo_boton == 1:
        ultimo_boton = 0
        inicio = time.ticks_ms()
        while ENC_SW.value() == 0:
            time.sleep_ms(10)
        duracion = time.ticks_diff(time.ticks_ms(), inicio)
        ultimo_boton = 1
        if duracion >= TIEMPO_BACK:
            return "BACK"
        else:
            return "OK"
    return None


# INICIO
apagar_motor()

limpiar()
mostrar("EXTRUSORA PET", 16, 5)
mostrar("----------------", 0, 18)
mostrar("Conectando WiFi", 8, 32)
mostrar("Espere...", 32, 50)
oled.show()

conectar_wifi()
mostrar_inicio()

while True:
    evento = leer_boton_encoder()
    if evento == "OK":
        break
    time.sleep_ms(10)

pantalla = "menu"
seleccion = 0
mostrar_menu()

t_web = time.ticks_ms()
INTERVALO_WEB = 3000
t_sensores = time.ticks_ms()
INTERVALO_SENSORES = 500


def actualizar_sensores():
    global temp_actual1
    lectura = sensores.leer_temp()
    if lectura >= 0:
        temp_actual1 = round(lectura, 1)


# BUCLE PRINCIPAL
while True:

    if time.ticks_diff(time.ticks_ms(), t_sensores) >= INTERVALO_SENSORES:
        t_sensores = time.ticks_ms()
        actualizar_sensores()
        if pantalla in ("calentamiento", "motor", "estado"):
            refrescar_pantalla_actual()

    if time.ticks_diff(time.ticks_ms(), t_web) >= INTERVALO_WEB:
        t_web = time.ticks_ms()
        if wifi_ok:
            enviar_web()

    giro = leer_encoder()
    evento = leer_boton_encoder()

    if pantalla == "menu":
        if giro == 1:
            seleccion += 1
            if seleccion >= len(menu_principal):
                seleccion = 0
            mostrar_menu()
        elif giro == -1:
            seleccion -= 1
            if seleccion < 0:
                seleccion = len(menu_principal) - 1
            mostrar_menu()
        elif evento == "OK":
            if seleccion == 0:
                pantalla = "config"
                seleccion = 0
                mostrar_config()
            elif seleccion == 1:
                pantalla = "calentamiento"
                seleccion = 0
                mostrar_calentamiento()
            elif seleccion == 2:
                pantalla = "motor"
                mostrar_motor()
            elif seleccion == 3:
                pantalla = "estado"
                mostrar_estado()

    elif pantalla == "config":
        if giro == 1:
            seleccion += 1
            if seleccion >= len(menu_config):
                seleccion = 0
            mostrar_config()
        elif giro == -1:
            seleccion -= 1
            if seleccion < 0:
                seleccion = len(menu_config) - 1
            mostrar_config()
        elif evento == "OK":
            if seleccion == 0:
                pantalla = "temp1"
                mostrar_temp1()
            elif seleccion == 1:
                pantalla = "temp2"
                mostrar_temp2()
            elif seleccion == 2:
                pantalla = "velocidad"
                mostrar_velocidad()
        elif evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()

    elif pantalla == "temp1":
        if giro == 1:
            temp_zona1 += 5
            if temp_zona1 > TEMP_MAX:
                temp_zona1 = TEMP_MAX
            mostrar_temp1()
        elif giro == -1:
            temp_zona1 -= 5
            if temp_zona1 < TEMP_MIN:
                temp_zona1 = TEMP_MIN
            mostrar_temp1()
        elif evento == "OK" or evento == "BACK":
            pantalla = "config"
            seleccion = 0
            mostrar_config()

    elif pantalla == "temp2":
        if giro == 1:
            temp_zona2 += 5
            if temp_zona2 > TEMP_MAX:
                temp_zona2 = TEMP_MAX
            mostrar_temp2()
        elif giro == -1:
            temp_zona2 -= 5
            if temp_zona2 < TEMP_MIN:
                temp_zona2 = TEMP_MIN
            mostrar_temp2()
        elif evento == "OK" or evento == "BACK":
            pantalla = "config"
            seleccion = 1
            mostrar_config()

    elif pantalla == "velocidad":
        if giro == 1:
            velocidad_motor += 5
            if velocidad_motor > 100:
                velocidad_motor = 100
            mostrar_velocidad()
        elif giro == -1:
            velocidad_motor -= 5
            if velocidad_motor < 0:
                velocidad_motor = 0
            mostrar_velocidad()
        elif evento == "OK" or evento == "BACK":
            pantalla = "config"
            seleccion = 2
            mostrar_config()

    elif pantalla == "calentamiento":
        if giro == 1 or giro == -1:
            seleccion = 1 - seleccion
            mostrar_calentamiento()
        elif evento == "OK":
            if seleccion == 0:
                calentamiento1 = not calentamiento1
            else:
                calentamiento2 = not calentamiento2
            mostrar_calentamiento()
        elif evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()

    elif pantalla == "motor":
        if evento == "OK":
            motor = not motor
            if motor:
                encender_motor()
            else:
                apagar_motor()
            mostrar_motor()
        elif evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()

    elif pantalla == "estado":
        if evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()
        else:
            mostrar_estado()

    time.sleep_ms(5)
