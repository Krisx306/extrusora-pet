# ============================================================
# FILARPET - SISTEMA INTELIGENTE DE EXTRUSION PET
# ESP32-S3 | MicroPython | MQTT
# LCD 16x2 | Encoder HW-040 | 2 MAX6675
# Control termico independiente | RPM | Produccion
# ============================================================

from machine import Pin, I2C
import time
import gc
import ujson

# ============================================================
# 1. CONFIGURACION DE PINES - NO MODIFICAR
# ============================================================

PIN_ENC_CLK = 4
PIN_ENC_DT = 5
PIN_ENC_SW = 6

PIN_DM_PUL = 7
PIN_LCD_SDA = 8
PIN_LCD_SCL = 9

PIN_MAX_CS1 = 10
PIN_MAX_CS2 = 11
PIN_MAX_SCK = 12
PIN_MAX_SO = 13

PIN_RPM = 14
PIN_DM_DIR = 15
PIN_DM_ENA = 16

PIN_RELE_Z1 = 17
PIN_RELE_Z2 = 18

# ============================================================
# 2. CONFIGURACION WIFI Y MQTT
# ============================================================

WIFI_SSID = "BRUNO"
WIFI_PASSWORD = "SIMONLOLA"

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "filarpet-esp32s3"

TOPIC_SENSORES = b"extrusora/sensores"
TOPIC_ESTADO = b"extrusora/estado"
TOPIC_COMANDOS = b"extrusora/comandos"

INTERVALO_MQTT = 3000

# ============================================================
# 3. PARAMETROS DEL SISTEMA
# ============================================================

LCD_ADDR = 0x27

CONSIGNA_Z1 = 180.0
CONSIGNA_Z2 = 180.0
HISTERESIS = 2.0

LIMITE_SEGURIDAD_C = 280.0

SEGURIDAD_HARDWARE_VERIFICADA = False

PULSOS_SENSOR_REV = None
PULSOS_POR_METRO = None

RELE_ACTIVO = 1
RELE_APAGADO = 0

# ============================================================
# 4. INICIALIZACION DE SALIDAS
# ============================================================

rele1 = Pin(PIN_RELE_Z1, Pin.OUT, value=0)
rele2 = Pin(PIN_RELE_Z2, Pin.OUT, value=0)

dm_pul = Pin(PIN_DM_PUL, Pin.OUT, value=0)
dm_dir = Pin(PIN_DM_DIR, Pin.OUT, value=0)
dm_ena = Pin(PIN_DM_ENA, Pin.OUT, value=1)

# ============================================================
# 5. ENCODER
# ============================================================

enc_clk = Pin(PIN_ENC_CLK, Pin.IN, Pin.PULL_UP)
enc_dt = Pin(PIN_ENC_DT, Pin.IN, Pin.PULL_UP)
enc_sw = Pin(PIN_ENC_SW, Pin.IN, Pin.PULL_UP)

estado_encoder = (enc_clk.value() << 1) | enc_dt.value()
acumulador_encoder = 0
movimiento_encoder = 0

TRANSICIONES = {
    (0, 1): 1, (1, 3): 1, (3, 2): 1, (2, 0): 1,
    (0, 2): -1, (2, 3): -1, (3, 1): -1, (1, 0): -1
}

def leer_encoder():
    global estado_encoder, acumulador_encoder, movimiento_encoder
    actual = (enc_clk.value() << 1) | enc_dt.value()
    if actual != estado_encoder:
        cambio = TRANSICIONES.get((estado_encoder, actual), 0)
        acumulador_encoder += cambio
        estado_encoder = actual
        if acumulador_encoder >= 4:
            movimiento_encoder += 1
            acumulador_encoder = 0
        elif acumulador_encoder <= -4:
            movimiento_encoder -= 1
            acumulador_encoder = 0

# ============================================================
# 6. BOTON DEL ENCODER - SIN BLOQUEAR
# ============================================================

boton_anterior = 1
boton_inicio = 0
boton_evento = None
boton_procesado = False

def leer_boton():
    global boton_anterior, boton_inicio, boton_evento, boton_procesado
    actual = enc_sw.value()
    ahora = time.ticks_ms()
    if actual == 0 and boton_anterior == 1:
        boton_inicio = ahora
        boton_procesado = False
    if actual == 0 and not boton_procesado:
        if time.ticks_diff(ahora, boton_inicio) >= 800:
            boton_evento = "LARGO"
            boton_procesado = True
    if actual == 1 and boton_anterior == 0:
        duracion = time.ticks_diff(ahora, boton_inicio)
        if not boton_procesado and duracion >= 40:
            boton_evento = "CORTO"
    boton_anterior = actual

# ============================================================
# 7. LCD 16x2 - PCF8574
# ============================================================

i2c = I2C(0, scl=Pin(PIN_LCD_SCL), sda=Pin(PIN_LCD_SDA), freq=100000)

LCD_RS = 0x01
LCD_EN = 0x04
LCD_BL = 0x08

def lcd_escribir(dato):
    i2c.writeto(LCD_ADDR, bytes([dato | LCD_BL]))

def lcd_pulso(dato):
    lcd_escribir(dato | LCD_EN)
    time.sleep_us(1)
    lcd_escribir(dato & ~LCD_EN)
    time.sleep_us(50)

def lcd_nibble(valor, rs=0):
    dato = (valor & 0xF0) | rs | LCD_BL
    lcd_pulso(dato)

def lcd_comando(cmd):
    lcd_nibble(cmd & 0xF0)
    lcd_nibble((cmd << 4) & 0xF0)
    if cmd == 0x01 or cmd == 0x02:
        time.sleep_ms(2)

def lcd_dato(dato):
    lcd_nibble(dato & 0xF0, LCD_RS)
    lcd_nibble((dato << 4) & 0xF0, LCD_RS)

def lcd_iniciar():
    time.sleep_ms(50)
    lcd_nibble(0x30)
    time.sleep_ms(5)
    lcd_nibble(0x30)
    time.sleep_us(150)
    lcd_nibble(0x30)
    lcd_nibble(0x20)
    lcd_comando(0x28)
    lcd_comando(0x0C)
    lcd_comando(0x06)
    lcd_comando(0x01)

def completar_linea(texto):
    texto = str(texto)[:16]
    while len(texto) < 16:
        texto += " "
    return texto

def lcd_mostrar(linea1, linea2=""):
    linea1 = completar_linea(linea1)
    linea2 = completar_linea(linea2)
    lcd_comando(0x80)
    for c in linea1:
        lcd_dato(ord(c))
    lcd_comando(0xC0)
    for c in linea2:
        lcd_dato(ord(c))

# ============================================================
# 8. MAX6675 - DOS TERMOCUPLAS
# ============================================================

max_sck = Pin(PIN_MAX_SCK, Pin.OUT, value=0)
max_so = Pin(PIN_MAX_SO, Pin.IN)
max_cs1 = Pin(PIN_MAX_CS1, Pin.OUT, value=1)
max_cs2 = Pin(PIN_MAX_CS2, Pin.OUT, value=1)

def leer_max6675(cs):
    max_sck.value(0)
    cs.value(0)
    time.sleep_us(2)
    dato = 0
    for i in range(16):
        max_sck.value(1)
        time.sleep_us(2)
        dato = (dato << 1) | max_so.value()
        max_sck.value(0)
        time.sleep_us(2)
    cs.value(1)
    if dato & 0x04:
        return None
    return ((dato >> 3) & 0x0FFF) * 0.25

temperatura_z1 = None
temperatura_z2 = None

def actualizar_temperaturas():
    global temperatura_z1, temperatura_z2
    try:
        temperatura_z1 = leer_max6675(max_cs1)
    except:
        temperatura_z1 = None
    try:
        temperatura_z2 = leer_max6675(max_cs2)
    except:
        temperatura_z2 = None

# ============================================================
# 9. CONTROL TERMICO
# ============================================================

zona1_habilitada = False
zona2_habilitada = False
calefaccion_z1 = False
calefaccion_z2 = False
alarma_z1 = ""
alarma_z2 = ""

def apagar_zona1():
    global calefaccion_z1
    rele1.value(RELE_APAGADO)
    calefaccion_z1 = False

def apagar_zona2():
    global calefaccion_z2
    rele2.value(RELE_APAGADO)
    calefaccion_z2 = False

def controlar_zona(numero, temperatura, consigna, habilitada):
    global calefaccion_z1, calefaccion_z2, alarma_z1, alarma_z2
    if numero == 1:
        rele = rele1
        estado = calefaccion_z1
    else:
        rele = rele2
        estado = calefaccion_z2
    alarma = ""
    if not SEGURIDAD_HARDWARE_VERIFICADA:
        alarma = "SEGURIDAD HW"
        estado = False
    elif not habilitada:
        estado = False
    elif temperatura is None:
        alarma = "TERMOCUPLA"
        estado = False
    elif temperatura >= LIMITE_SEGURIDAD_C:
        alarma = "SOBRETEMP"
        estado = False
    else:
        if temperatura <= consigna - HISTERESIS:
            estado = True
        elif temperatura >= consigna:
            estado = False
    rele.value(RELE_ACTIVO if estado else RELE_APAGADO)
    if numero == 1:
        calefaccion_z1 = estado
        alarma_z1 = alarma
    else:
        calefaccion_z2 = estado
        alarma_z2 = alarma

def actualizar_control_termico():
    controlar_zona(1, temperatura_z1, CONSIGNA_Z1, zona1_habilitada)
    controlar_zona(2, temperatura_z2, CONSIGNA_Z2, zona2_habilitada)

# ============================================================
# 10. SENSOR RPM
# ============================================================

rpm_sensor = Pin(PIN_RPM, Pin.IN, Pin.PULL_UP)
pulsos_rpm = 0
ultimo_pulso_rpm = 0

def contar_pulso(pin):
    global pulsos_rpm, ultimo_pulso_rpm
    ahora = time.ticks_us()
    if time.ticks_diff(ahora, ultimo_pulso_rpm) > 1000:
        pulsos_rpm += 1
        ultimo_pulso_rpm = ahora

rpm_sensor.irq(trigger=Pin.IRQ_FALLING, handler=contar_pulso)

rpm_anterior = 0
tiempo_rpm_anterior = time.ticks_ms()
rpm_actual = None

def actualizar_rpm():
    global rpm_anterior, tiempo_rpm_anterior, rpm_actual
    if PULSOS_SENSOR_REV is None:
        rpm_actual = None
        return
    ahora = time.ticks_ms()
    dt = time.ticks_diff(ahora, tiempo_rpm_anterior)
    if dt >= 1000:
        nuevos = pulsos_rpm - rpm_anterior
        rpm_actual = (nuevos * 60000) / (PULSOS_SENSOR_REV * dt)
        rpm_anterior = pulsos_rpm
        tiempo_rpm_anterior = ahora

# ============================================================
# 11. PRODUCCION
# ============================================================

def obtener_produccion():
    if PULSOS_POR_METRO is None:
        return None
    return pulsos_rpm / PULSOS_POR_METRO

# ============================================================
# 12. WIFI Y MQTT
# ============================================================

wifi_ok = False
mqtt_ok = False
mqtt_client = None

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

def on_mqtt_message(topic, msg):
    global zona1_habilitada, zona2_habilitada
    global CONSIGNA_Z1, CONSIGNA_Z2, HISTERESIS
    try:
        data = ujson.loads(msg)
        accion = data.get("action")

        if accion == "set_cal1":
            zona1_habilitada = bool(data.get("value"))
        elif accion == "set_cal2":
            zona2_habilitada = bool(data.get("value"))
        elif accion == "set_temp1":
            CONSIGNA_Z1 = max(0, min(LIMITE_SEGURIDAD_C - 1, float(data.get("value", 180))))
        elif accion == "set_temp2":
            CONSIGNA_Z2 = max(0, min(LIMITE_SEGURIDAD_C - 1, float(data.get("value", 180))))
        elif accion == "set_velocidad":
            pass
        elif accion == "set_motor":
            pass
        elif accion == "emergency_stop":
            zona1_habilitada = False
            zona2_habilitada = False
            apagar_zona1()
            apagar_zona2()

        publicar_estado()
    except:
        pass

def conectar_mqtt():
    global mqtt_client, mqtt_ok
    try:
        from umqtt.simple import MQTTClient
        mqtt_client = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER, port=MQTT_PORT)
        mqtt_client.set_callback(on_mqtt_message)
        mqtt_client.connect()
        mqtt_client.subscribe(TOPIC_COMANDOS)
        mqtt_ok = True
    except:
        mqtt_ok = False

def publicar_sensores():
    if not mqtt_ok or not mqtt_client:
        return
    try:
        t1 = temperatura_z1 if temperatura_z1 is not None else 0
        t2 = temperatura_z2 if temperatura_z2 is not None else 0
        r = rpm_actual if rpm_actual is not None else 0
        payload = ujson.dumps({
            "temp1": round(t1, 1),
            "temp2": round(t2, 1),
            "rpm": round(r, 1),
            "temp_obj1": CONSIGNA_Z1,
            "temp_obj2": CONSIGNA_Z2,
            "velocidad": 0,
        })
        mqtt_client.publish(TOPIC_SENSORES, payload)
    except:
        pass

def publicar_estado():
    if not mqtt_ok or not mqtt_client:
        return
    try:
        payload = ujson.dumps({
            "motor": False,
            "cal1": calefaccion_z1,
            "cal2": calefaccion_z2,
            "velocidad": 0,
            "temp_obj1": CONSIGNA_Z1,
            "temp_obj2": CONSIGNA_Z2,
        })
        mqtt_client.publish(TOPIC_ESTADO, payload)
    except:
        pass

# ============================================================
# 13. MENU PRINCIPAL
# ============================================================

MENU = [
    "Temperaturas",
    "Control termico",
    "Motor paso a paso",
    "Velocidad / RPM",
    "Produccion",
    "Configuracion",
    "Alarmas",
    "Estado sistema"
]

menu_index = 0
pantalla = "MENU"

motor_velocidad = 5.0
motor_aceleracion = 2.0
motor_sentido = "HORARIO"

parametro_index = 0
editando = False

parametros = [
    "CONSIGNA Z1",
    "CONSIGNA Z2",
    "HISTERESIS"
]

# ============================================================
# 14. VISUALIZACION
# ============================================================

def mostrar_menu():
    lcd_mostrar("FILARPET MENU", ">" + MENU[menu_index])

def mostrar_temperaturas():
    t1 = "--.-" if temperatura_z1 is None else "{:.1f}".format(temperatura_z1)
    t2 = "--.-" if temperatura_z2 is None else "{:.1f}".format(temperatura_z2)
    lcd_mostrar("Z1:" + t1 + " Z2:" + t2, "LARGO = volver")

def mostrar_control():
    lcd_mostrar(
        "Z1:{} SP:{:.0f}".format("ON" if zona1_habilitada else "OFF", CONSIGNA_Z1),
        "Z2:{} SP:{:.0f}".format("ON" if zona2_habilitada else "OFF", CONSIGNA_Z2)
    )

def mostrar_motor():
    lcd_mostrar("MOTOR STANDBY", "{:.1f} RPM {}".format(motor_velocidad, motor_sentido[:4]))

def mostrar_velocidad():
    if rpm_actual is None:
        lcd_mostrar("RPM SIN CONFIG", "Configurar PPR")
    else:
        lcd_mostrar("RPM: {:.1f}".format(rpm_actual), "Pulsos: {}".format(pulsos_rpm))

def mostrar_produccion():
    metros = obtener_produccion()
    if metros is None:
        lcd_mostrar("PRODUCCION", "Calibrar sensor")
    else:
        lcd_mostrar("Metros: {:.2f}".format(metros), "Pulsos: {}".format(pulsos_rpm))

def mostrar_configuracion():
    if parametro_index == 0:
        nombre = "CONSIGNA Z1"
        valor = CONSIGNA_Z1
    elif parametro_index == 1:
        nombre = "CONSIGNA Z2"
        valor = CONSIGNA_Z2
    else:
        nombre = "HISTERESIS"
        valor = HISTERESIS
    prefijo = "*" if editando else ""
    lcd_mostrar(prefijo + nombre, "{:.1f} C".format(valor))

def mostrar_alarmas():
    if alarma_z1 or alarma_z2:
        lcd_mostrar("Z1:" + (alarma_z1 or "OK"), "Z2:" + (alarma_z2 or "OK"))
    else:
        lcd_mostrar("SIN ALARMAS", "Sistema normal")

def mostrar_estado():
    w = "W" if mqtt_ok else ""
    lcd_mostrar(
        "Z1:{} Z2:{} {}".format("ON" if calefaccion_z1 else "OF", "ON" if calefaccion_z2 else "OF", w),
        "DM542: STANDBY"
    )

def mostrar_pantalla():
    if pantalla == "MENU":
        mostrar_menu()
    elif pantalla == "TEMPERATURAS":
        mostrar_temperaturas()
    elif pantalla == "CONTROL":
        mostrar_control()
    elif pantalla == "MOTOR":
        mostrar_motor()
    elif pantalla == "RPM":
        mostrar_velocidad()
    elif pantalla == "PRODUCCION":
        mostrar_produccion()
    elif pantalla == "CONFIG":
        mostrar_configuracion()
    elif pantalla == "ALARMAS":
        mostrar_alarmas()
    elif pantalla == "ESTADO":
        mostrar_estado()

# ============================================================
# 15. EDICION DE PARAMETROS
# ============================================================

def modificar_parametro(direccion):
    global CONSIGNA_Z1, CONSIGNA_Z2, HISTERESIS
    if parametro_index == 0:
        CONSIGNA_Z1 += direccion
        if CONSIGNA_Z1 < 0:
            CONSIGNA_Z1 = 0
        if CONSIGNA_Z1 >= LIMITE_SEGURIDAD_C:
            CONSIGNA_Z1 = LIMITE_SEGURIDAD_C - 1
    elif parametro_index == 1:
        CONSIGNA_Z2 += direccion
        if CONSIGNA_Z2 < 0:
            CONSIGNA_Z2 = 0
        if CONSIGNA_Z2 >= LIMITE_SEGURIDAD_C:
            CONSIGNA_Z2 = LIMITE_SEGURIDAD_C - 1
    elif parametro_index == 2:
        HISTERESIS += direccion * 0.5
        if HISTERESIS < 0.5:
            HISTERESIS = 0.5
        if HISTERESIS > 20:
            HISTERESIS = 20

# ============================================================
# 16. ACCIONES DEL MENU
# ============================================================

def entrar_menu():
    global pantalla, parametro_index, editando
    if menu_index == 0:
        pantalla = "TEMPERATURAS"
    elif menu_index == 1:
        pantalla = "CONTROL"
    elif menu_index == 2:
        pantalla = "MOTOR"
    elif menu_index == 3:
        pantalla = "RPM"
    elif menu_index == 4:
        pantalla = "PRODUCCION"
    elif menu_index == 5:
        pantalla = "CONFIG"
        parametro_index = 0
        editando = False
    elif menu_index == 6:
        pantalla = "ALARMAS"
    elif menu_index == 7:
        pantalla = "ESTADO"
    mostrar_pantalla()

def pulsacion_corta():
    global pantalla, zona1_habilitada, zona2_habilitada
    global parametro_index, editando
    if pantalla == "MENU":
        entrar_menu()
    elif pantalla == "CONTROL":
        if not zona1_habilitada:
            zona1_habilitada = True
        elif not zona2_habilitada:
            zona2_habilitada = True
        else:
            zona1_habilitada = False
            zona2_habilitada = False
        publicar_estado()
        mostrar_control()
    elif pantalla == "CONFIG":
        if editando:
            editando = False
        else:
            parametro_index += 1
            if parametro_index >= len(parametros):
                parametro_index = 0
            editando = True
        mostrar_configuracion()
    elif pantalla == "MOTOR":
        lcd_mostrar("DM542 STANDBY", "Sin pulsos salida")

def pulsacion_larga():
    global pantalla, editando
    if pantalla != "MENU":
        pantalla = "MENU"
        editando = False
        mostrar_menu()

# ============================================================
# 17. INICIO DEL SISTEMA
# ============================================================

lcd_iniciar()
apagar_zona1()
apagar_zona2()

lcd_mostrar("FILARPET", "Iniciando...")
time.sleep_ms(1000)

lcd_mostrar("Conectando WiFi", "Espere...")
conectar_wifi()

if wifi_ok:
    lcd_mostrar("WiFi OK", "Conectando MQTT")
    time.sleep_ms(500)
    conectar_mqtt()
    lcd_mostrar("MQTT " + ("OK" if mqtt_ok else "FALLO"), "")
else:
    lcd_mostrar("WiFi FALLO", "Modo offline")

time.sleep_ms(1000)

lcd_mostrar("SISTEMA LISTO", "DM542 STANDBY")
time.sleep_ms(1000)

pantalla = "MENU"
mostrar_menu()

# ============================================================
# 18. BUCLE PRINCIPAL
# ============================================================

ultimo_sensor = time.ticks_ms()
ultimo_control = time.ticks_ms()
ultimo_display = time.ticks_ms()
ultimo_rpm = time.ticks_ms()
ultimo_mqtt = time.ticks_ms()

while True:

    ahora = time.ticks_ms()

    leer_encoder()
    leer_boton()

    if movimiento_encoder != 0:
        direccion = movimiento_encoder
        movimiento_encoder = 0
        if pantalla == "MENU":
            menu_index += direccion
            menu_index %= len(MENU)
            mostrar_menu()
        elif pantalla == "CONFIG":
            if editando:
                modificar_parametro(direccion)
            else:
                parametro_index += direccion
                parametro_index %= len(parametros)
            mostrar_configuracion()
        elif pantalla == "CONTROL":
            mostrar_control()

    if boton_evento is not None:
        evento = boton_evento
        boton_evento = None
        if evento == "CORTO":
            pulsacion_corta()
        elif evento == "LARGO":
            pulsacion_larga()

    if time.ticks_diff(ahora, ultimo_sensor) >= 300:
        actualizar_temperaturas()
        ultimo_sensor = ahora

    if time.ticks_diff(ahora, ultimo_control) >= 200:
        actualizar_control_termico()
        ultimo_control = ahora

    if time.ticks_diff(ahora, ultimo_rpm) >= 1000:
        actualizar_rpm()
        ultimo_rpm = ahora

    if time.ticks_diff(ahora, ultimo_mqtt) >= INTERVALO_MQTT:
        ultimo_mqtt = ahora
        if mqtt_ok:
            try:
                mqtt_client.check_msg()
                publicar_sensores()
                publicar_estado()
            except:
                mqtt_ok = False
                gc.collect()

    if time.ticks_diff(ahora, ultimo_display) >= 1000:
        if pantalla != "MENU":
            mostrar_pantalla()
        ultimo_display = ahora

    time.sleep_ms(5)
