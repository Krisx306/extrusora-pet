from machine import Pin, I2C
import ssd1306
import sensores
import time
import gc
import ujson


# =========================================================
# CONFIGURACION WiFi Y SERVIDOR
# =========================================================

WIFI_SSID = "BRUNO"
WIFI_PASSWORD = "SIMONLOLA"
SERVER_URL = "https://extrusora-pet.onrender.com/api/sensor"

TEMP_MIN = 50
TEMP_MAX = 280
VELOCIDAD_MIN = 0
VELOCIDAD_MAX = 100


# =========================================================
# OLED SSD1306 128x64
# =========================================================

SDA_PIN = 8
SCL_PIN = 9

i2c = I2C(0, sda=Pin(SDA_PIN), scl=Pin(SCL_PIN), freq=100000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3C)


# =========================================================
# ENCODER HW-040
# =========================================================

ENC_CLK = Pin(4, Pin.IN, Pin.PULL_UP)
ENC_DT = Pin(5, Pin.IN, Pin.PULL_UP)
ENC_SW = Pin(6, Pin.IN, Pin.PULL_UP)


# =========================================================
# RELES
# =========================================================

RELE_RESISTENCIA = Pin(15, Pin.OUT)
RELE_MOTOR = Pin(16, Pin.OUT)

RESISTENCIA_ON = 1
RESISTENCIA_OFF = 0
MOTOR_ON = 0
MOTOR_OFF = 1


# =========================================================
# APAGAR TODO AL ARRANCAR
# =========================================================

RELE_RESISTENCIA.value(RESISTENCIA_OFF)
RELE_MOTOR.value(MOTOR_OFF)


# =========================================================
# PARAMETROS DEL SISTEMA
# =========================================================

temp_zona1 = 180
temp_zona2 = 190
velocidad_motor = 40


# =========================================================
# TEMPERATURAS Y RPM (temp_actual1 y rpm_actual desde sensores reales)
# =========================================================

temp_actual1 = 25
temp_actual2 = 25
rpm_actual = 0.0


# =========================================================
# ESTADOS
# =========================================================

calentamiento = False
motor = False
wifi_ok = False
web_ok = False


# =========================================================
# MENUS
# =========================================================

menu_principal = [
    "CONFIGURACION",
    "CALENTAMIENTO",
    "MOTOR",
    "ESTADO"
]

menu_config = [
    "TEMP ZONA 1",
    "TEMP ZONA 2",
    "VELOCIDAD"
]


# =========================================================
# CONTROL DE PANTALLA
# =========================================================

pantalla = "inicio"
seleccion = 0


# =========================================================
# VARIABLES DEL ENCODER
# =========================================================

ultimo_clk = ENC_CLK.value()
ultimo_boton = 1
TIEMPO_BACK = 1000


# =========================================================
# WIFI
# =========================================================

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
            "calentamiento": calentamiento,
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


# =========================================================
# PROCESAR COMANDOS RECIBIDOS DESDE LA WEB
# =========================================================

def procesar_comandos(comandos):
    global temp_zona1, temp_zona2, velocidad_motor, calentamiento, motor

    for cmd in comandos:
        accion = cmd.get("action")

        if accion == "set_calentamiento":
            calentamiento = bool(cmd.get("value"))
            if calentamiento:
                encender_resistencia()
            else:
                apagar_resistencia()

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
            velocidad_motor = max(VELOCIDAD_MIN, min(VELOCIDAD_MAX, val))

        elif accion == "emergency_stop":
            calentamiento = False
            motor = False
            apagar_todo()

    refrescar_pantalla_actual()


# =========================================================
# FUNCIONES OLED
# =========================================================

def limpiar():
    oled.fill(0)

def mostrar(texto, x, y):
    oled.text(texto, x, y)

def icono_wifi():
    if wifi_ok and web_ok:
        oled.text("W", 120, 0)
    elif wifi_ok:
        oled.text("w", 120, 0)


# =========================================================
# PANTALLAS
# =========================================================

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
    mostrar("T1:", 0, 21)
    mostrar(str(temp_actual1), 25, 21)
    mostrar("/", 52, 21)
    mostrar(str(temp_zona1), 65, 21)
    mostrar("T2:", 0, 32)
    mostrar(str(temp_actual2), 25, 32)
    mostrar("/", 52, 32)
    mostrar(str(temp_zona2), 65, 32)
    if calentamiento:
        mostrar("CAL: ON", 35, 43)
        mostrar("PULSAR PARAR", 8, 54)
    else:
        mostrar("CAL: OFF", 32, 43)
        mostrar("PULSAR INICIAR", 0, 54)
    oled.show()

def mostrar_motor():
    limpiar()
    mostrar("MOTOR", 40, 0)
    mostrar("----------------", 0, 10)
    mostrar("VELOCIDAD:", 4, 20)
    mostrar(str(velocidad_motor) + " %", 88, 20)
    mostrar("RPM:", 4, 31)
    mostrar(str(int(rpm_actual)), 88, 31)
    if motor:
        mostrar("MOTOR: ON", 30, 43)
        mostrar("PULSAR PARAR", 8, 54)
    else:
        mostrar("MOTOR: OFF", 27, 43)
        mostrar("PULSAR ARRANCAR", 0, 54)
    oled.show()

def mostrar_estado():
    limpiar()
    mostrar("ESTADO SISTEMA", 0, 0)
    icono_wifi()
    mostrar("----------------", 0, 10)
    if calentamiento:
        mostrar("CAL: ON", 0, 20)
    else:
        mostrar("CAL: OFF", 0, 20)
    if motor:
        mostrar("MOT: ON", 68, 20)
    else:
        mostrar("MOT: OFF", 68, 20)
    mostrar("T1: " + str(temp_actual1) + " C", 0, 32)
    mostrar("T2: " + str(temp_actual2) + " C", 0, 43)
    mostrar("RPM: " + str(int(rpm_actual)), 0, 54)
    oled.show()


# =========================================================
# REFRESCAR PANTALLA ACTUAL (tras aplicar comandos remotos)
# =========================================================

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


# =========================================================
# CONTROL DE RELES
# =========================================================

def encender_resistencia():
    RELE_RESISTENCIA.value(RESISTENCIA_ON)

def apagar_resistencia():
    RELE_RESISTENCIA.value(RESISTENCIA_OFF)

def encender_motor():
    RELE_MOTOR.value(MOTOR_ON)

def apagar_motor():
    RELE_MOTOR.value(MOTOR_OFF)

def apagar_todo():
    RELE_RESISTENCIA.value(RESISTENCIA_OFF)
    RELE_MOTOR.value(MOTOR_OFF)


# =========================================================
# LEER GIRO DEL ENCODER
# =========================================================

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


# =========================================================
# LEER PULSADOR DEL ENCODER
# =========================================================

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


# =========================================================
# INICIO
# =========================================================

apagar_todo()

limpiar()
mostrar("EXTRUSORA PET", 16, 5)
mostrar("----------------", 0, 18)
mostrar("Conectando WiFi", 8, 32)
mostrar("Espere...", 32, 50)
oled.show()

conectar_wifi()

mostrar_inicio()


# =========================================================
# ESPERAR PULSACION
# =========================================================

while True:
    evento = leer_boton_encoder()
    if evento == "OK":
        break
    time.sleep_ms(10)


# =========================================================
# ENTRAR AL MENU
# =========================================================

pantalla = "menu"
seleccion = 0
mostrar_menu()


# =========================================================
# TEMPORIZADORES
# =========================================================

t_web = time.ticks_ms()
INTERVALO_WEB = 3000

t_sensores = time.ticks_ms()
INTERVALO_SENSORES = 500


# =========================================================
# LECTURA DE SENSORES (MAX6675 zona 1, FC-03 RPM)
# La zona 2 no tiene termopar fisico: se simula acercandose
# al objetivo cuando el calentamiento esta activo.
# =========================================================

def actualizar_sensores():
    global temp_actual1, temp_actual2, rpm_actual
    lectura = sensores.leer_temp()
    if lectura >= 0:
        temp_actual1 = round(lectura, 1)
    rpm_actual = round(sensores.leer_rpm(), 1)

    if calentamiento and temp_actual2 < temp_zona2:
        temp_actual2 = min(temp_zona2, temp_actual2 + 2)
    elif temp_actual2 > 25:
        temp_actual2 = max(25, temp_actual2 - 1)


# =========================================================
# BUCLE PRINCIPAL
# =========================================================

while True:

    # Leer sensores cada 500 ms
    if time.ticks_diff(time.ticks_ms(), t_sensores) >= INTERVALO_SENSORES:
        t_sensores = time.ticks_ms()
        actualizar_sensores()
        if pantalla in ("calentamiento", "motor", "estado"):
            refrescar_pantalla_actual()

    # Enviar datos a la web cada 3 segundos
    if time.ticks_diff(time.ticks_ms(), t_web) >= INTERVALO_WEB:
        t_web = time.ticks_ms()
        if wifi_ok:
            enviar_web()

    # Leer encoder
    giro = leer_encoder()
    evento = leer_boton_encoder()

    # MENU PRINCIPAL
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
                mostrar_calentamiento()
            elif seleccion == 2:
                pantalla = "motor"
                mostrar_motor()
            elif seleccion == 3:
                pantalla = "estado"
                mostrar_estado()

    # CONFIGURACION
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

    # TEMPERATURA ZONA 1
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
        elif evento == "OK":
            pantalla = "config"
            seleccion = 0
            mostrar_config()
        elif evento == "BACK":
            pantalla = "config"
            seleccion = 0
            mostrar_config()

    # TEMPERATURA ZONA 2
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
        elif evento == "OK":
            pantalla = "config"
            seleccion = 1
            mostrar_config()
        elif evento == "BACK":
            pantalla = "config"
            seleccion = 1
            mostrar_config()

    # VELOCIDAD
    elif pantalla == "velocidad":
        if giro == 1:
            velocidad_motor += 5
            if velocidad_motor > VELOCIDAD_MAX:
                velocidad_motor = VELOCIDAD_MAX
            mostrar_velocidad()
        elif giro == -1:
            velocidad_motor -= 5
            if velocidad_motor < VELOCIDAD_MIN:
                velocidad_motor = VELOCIDAD_MIN
            mostrar_velocidad()
        elif evento == "OK":
            pantalla = "config"
            seleccion = 2
            mostrar_config()
        elif evento == "BACK":
            pantalla = "config"
            seleccion = 2
            mostrar_config()

    # CALENTAMIENTO
    elif pantalla == "calentamiento":
        if evento == "OK":
            calentamiento = not calentamiento
            if calentamiento:
                encender_resistencia()
            else:
                apagar_resistencia()
            mostrar_calentamiento()
        elif evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()

    # MOTOR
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

    # ESTADO
    elif pantalla == "estado":
        if evento == "BACK":
            pantalla = "menu"
            seleccion = 0
            mostrar_menu()
        else:
            mostrar_estado()

    time.sleep_ms(5)
