from machine import Pin, I2C
import ssd1306
import time


# =========================================================
# CONFIGURACION WiFi
# =========================================================

WIFI_SSID = "BRUNO"
WIFI_PASSWORD = "SIMONLOLA"

wifi_ok = False


# =========================================================
# OLED SSD1306 128x64
# =========================================================

SDA_PIN = 8
SCL_PIN = 9

i2c = I2C(
    0,
    sda=Pin(SDA_PIN),
    scl=Pin(SCL_PIN),
    freq=100000
)

oled = ssd1306.SSD1306_I2C(
    128,
    64,
    i2c,
    addr=0x3C
)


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


# =========================================================
# LOGICA DE LOS RELES
# =========================================================

# GPIO 15 - RESISTENCIA
# 0 = OFF
# 1 = ON

RESISTENCIA_ON = 1
RESISTENCIA_OFF = 0


# GPIO 16 - MOTOR
# 0 = ON
# 1 = OFF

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
# TEMPERATURAS SIMULADAS
# =========================================================
#
# Todavia no tenemos sensor de temperatura.
# =========================================================

temp_actual1 = 25
temp_actual2 = 25


# =========================================================
# ESTADOS
# =========================================================

calentamiento = False
motor = False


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

tiempo_presionado = 0

TIEMPO_BACK = 1000


# =========================================================
# FUNCION WiFi
# =========================================================

def conectar_wifi():

    global wifi_ok

    import network

    limpiar()
    mostrar("Conectando WiFi", 8, 32)
    mostrar(WIFI_SSID, 32, 44)
    oled.show()

    print("Conectando a", WIFI_SSID + "...")

    miRed = network.WLAN(network.STA_IF)
    miRed.active(True)
    miRed.config(protocol=network.MODE_11B | network.MODE_11G | network.MODE_11N)
    miRed.config(pm=miRed.PM_NONE)

    if not miRed.isconnected():
        miRed.connect(WIFI_SSID, WIFI_PASSWORD)
        timeout = time.ticks_ms()
        while not miRed.isconnected():
            if time.ticks_diff(time.ticks_ms(), timeout) > 10000:
                print("Tiempo de espera agotado")
                break
            time.sleep_ms(100)

    wifi_ok = miRed.isconnected()

    limpiar()

    if wifi_ok:
        ip = miRed.ifconfig()[0]
        mostrar("WiFi: OK", 32, 28)
        mostrar(ip, 16, 44)
        oled.show()
        print("Conexion exitosa!")
        print("IP:", ip)
    else:
        mostrar("WiFi: ERROR", 20, 28)
        mostrar("Sin conexion", 16, 44)
        oled.show()
        print("No se pudo conectar")

    time.sleep(2)


# =========================================================
# FUNCIONES OLED
# =========================================================

def limpiar():
    oled.fill(0)


def mostrar(texto, x, y):
    oled.text(texto, x, y)


# =========================================================
# PANTALLA INICIAL
# =========================================================

def mostrar_inicio():

    limpiar()

    mostrar("EXTRUSORA PET", 16, 5)

    mostrar("----------------", 0, 18)

    mostrar("SISTEMA LISTO", 20, 32)

    mostrar("PULSAR CONTINUAR", 0, 50)

    oled.show()


# =========================================================
# MENU PRINCIPAL
# =========================================================

def mostrar_menu():

    limpiar()

    mostrar("EXTRUSORA PET", 8, 0)

    mostrar("----------------", 0, 10)

    for i in range(len(menu_principal)):

        y = 20 + (i * 9)

        if i == seleccion:
            mostrar(">", 0, y)

        mostrar(menu_principal[i], 9, y)

    oled.show()


# =========================================================
# MENU CONFIGURACION
# =========================================================

def mostrar_config():

    limpiar()

    mostrar("CONFIGURACION", 8, 0)

    mostrar("----------------", 0, 10)

    for i in range(len(menu_config)):

        y = 20 + (i * 9)

        if i == seleccion:
            mostrar(">", 0, y)

        mostrar(menu_config[i], 9, y)

    oled.show()


# =========================================================
# TEMPERATURA ZONA 1
# =========================================================

def mostrar_temp1():

    limpiar()

    mostrar("TEMP ZONA 1", 16, 0)

    mostrar("----------------", 0, 10)

    mostrar("OBJETIVO:", 8, 22)

    mostrar(str(temp_zona1) + " C", 80, 22)

    mostrar("GIRAR CAMBIAR", 8, 40)

    mostrar("PULSAR GUARDAR", 0, 54)

    oled.show()


# =========================================================
# TEMPERATURA ZONA 2
# =========================================================

def mostrar_temp2():

    limpiar()

    mostrar("TEMP ZONA 2", 16, 0)

    mostrar("----------------", 0, 10)

    mostrar("OBJETIVO:", 8, 22)

    mostrar(str(temp_zona2) + " C", 80, 22)

    mostrar("GIRAR CAMBIAR", 8, 40)

    mostrar("PULSAR GUARDAR", 0, 54)

    oled.show()


# =========================================================
# VELOCIDAD
# =========================================================

def mostrar_velocidad():

    limpiar()

    mostrar("VELOCIDAD MOTOR", 0, 0)

    mostrar("----------------", 0, 10)

    mostrar("VELOCIDAD:", 4, 22)

    mostrar(str(velocidad_motor) + " %", 80, 22)

    mostrar("GIRAR CAMBIAR", 8, 40)

    mostrar("PULSAR GUARDAR", 0, 54)

    oled.show()


# =========================================================
# CALENTAMIENTO
# =========================================================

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


# =========================================================
# MOTOR
# =========================================================

def mostrar_motor():

    limpiar()

    mostrar("MOTOR", 40, 0)

    mostrar("----------------", 0, 10)

    mostrar("VELOCIDAD:", 4, 23)

    mostrar(str(velocidad_motor) + " %", 80, 23)

    if motor:

        mostrar("MOTOR: ON", 30, 40)
        mostrar("PULSAR PARAR", 8, 54)

    else:

        mostrar("MOTOR: OFF", 27, 40)
        mostrar("PULSAR ARRANCAR", 0, 54)

    oled.show()


# =========================================================
# ESTADO DEL SISTEMA
# =========================================================

def mostrar_estado():

    limpiar()

    mostrar("ESTADO SISTEMA", 0, 0)

    mostrar("----------------", 0, 10)

    # Resistencia

    if calentamiento:

        mostrar("CAL: ON", 0, 22)

    else:

        mostrar("CAL: OFF", 0, 22)

    # Motor

    if motor:

        mostrar("MOT: ON", 68, 22)

    else:

        mostrar("MOT: OFF", 68, 22)

    # Temperaturas

    mostrar("T1: " + str(temp_actual1) + " C", 0, 34)

    mostrar("T2: " + str(temp_actual2) + " C", 0, 44)

    # WiFi

    if wifi_ok:

        mostrar("WiFi: OK", 0, 56)

    else:

        mostrar("WiFi: OFF", 0, 56)

    oled.show()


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
#
# Retorna:
#
#  1 = giro derecha
# -1 = giro izquierda
#  0 = sin movimiento
#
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
#
# Pulsacion corta = OK
# Pulsacion larga = BACK
#
# =========================================================

def leer_boton_encoder():

    global ultimo_boton

    if ENC_SW.value() == 0 and ultimo_boton == 1:

        ultimo_boton = 0

        inicio = time.ticks_ms()

        # Esperar mientras permanece presionado

        while ENC_SW.value() == 0:

            time.sleep_ms(10)

        duracion = time.ticks_diff(
            time.ticks_ms(),
            inicio
        )

        ultimo_boton = 1

        # Pulsacion larga = BACK

        if duracion >= TIEMPO_BACK:

            return "BACK"

        # Pulsacion corta = OK

        else:

            return "OK"

    return None


# =========================================================
# INICIO
# =========================================================

apagar_todo()

conectar_wifi()

mostrar_inicio()


# =========================================================
# ESPERAR PULSACION PARA CONTINUAR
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
# BUCLE PRINCIPAL
# =========================================================

while True:

    # -----------------------------------------------------
    # Leer encoder
    # -----------------------------------------------------

    giro = leer_encoder()

    evento = leer_boton_encoder()


    # =====================================================
    # MENU PRINCIPAL
    # =====================================================

    if pantalla == "menu":

        # Girar derecha

        if giro == 1:

            seleccion += 1

            if seleccion >= len(menu_principal):

                seleccion = 0

            mostrar_menu()


        # Girar izquierda

        elif giro == -1:

            seleccion -= 1

            if seleccion < 0:

                seleccion = len(menu_principal) - 1

            mostrar_menu()


        # Pulsacion corta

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


    # =====================================================
    # CONFIGURACION
    # =====================================================

    elif pantalla == "config":

        # Giro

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


        # OK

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


        # BACK

        elif evento == "BACK":

            pantalla = "menu"

            seleccion = 0

            mostrar_menu()


    # =====================================================
    # TEMPERATURA ZONA 1
    # =====================================================

    elif pantalla == "temp1":

        # Aumentar

        if giro == 1:

            temp_zona1 += 5

            if temp_zona1 > 250:

                temp_zona1 = 250

            mostrar_temp1()


        # Disminuir

        elif giro == -1:

            temp_zona1 -= 5

            if temp_zona1 < 0:

                temp_zona1 = 0

            mostrar_temp1()


        # Guardar

        elif evento == "OK":

            pantalla = "config"

            seleccion = 0

            mostrar_config()


        # BACK

        elif evento == "BACK":

            pantalla = "config"

            seleccion = 0

            mostrar_config()


    # =====================================================
    # TEMPERATURA ZONA 2
    # =====================================================

    elif pantalla == "temp2":

        if giro == 1:

            temp_zona2 += 5

            if temp_zona2 > 250:

                temp_zona2 = 250

            mostrar_temp2()


        elif giro == -1:

            temp_zona2 -= 5

            if temp_zona2 < 0:

                temp_zona2 = 0

            mostrar_temp2()


        elif evento == "OK":

            pantalla = "config"

            seleccion = 1

            mostrar_config()


        elif evento == "BACK":

            pantalla = "config"

            seleccion = 1

            mostrar_config()


    # =====================================================
    # VELOCIDAD
    # =====================================================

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


        elif evento == "OK":

            pantalla = "config"

            seleccion = 2

            mostrar_config()


        elif evento == "BACK":

            pantalla = "config"

            seleccion = 2

            mostrar_config()


    # =====================================================
    # CALENTAMIENTO
    # =====================================================

    elif pantalla == "calentamiento":

        # Pulsacion corta:
        # encender / apagar resistencia

        if evento == "OK":

            calentamiento = not calentamiento

            if calentamiento:

                encender_resistencia()

            else:

                apagar_resistencia()

            mostrar_calentamiento()


        # Pulsacion larga:
        # volver al menu SIN apagar

        elif evento == "BACK":

            pantalla = "menu"

            seleccion = 0

            mostrar_menu()


    # =====================================================
    # MOTOR
    # =====================================================

    elif pantalla == "motor":

        # Pulsacion corta:
        # encender / apagar motor

        if evento == "OK":

            motor = not motor

            if motor:

                encender_motor()

            else:

                apagar_motor()

            mostrar_motor()


        # Pulsacion larga:
        # volver al menu SIN apagar

        elif evento == "BACK":

            pantalla = "menu"

            seleccion = 0

            mostrar_menu()


    # =====================================================
    # ESTADO
    # =====================================================

    elif pantalla == "estado":

        if evento == "BACK":

            pantalla = "menu"

            seleccion = 0

            mostrar_menu()

        else:

            mostrar_estado()


    # =====================================================
    # PEQUENA PAUSA
    # =====================================================

    time.sleep_ms(5)