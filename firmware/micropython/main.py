from machine import Pin, I2C, PWM, disable_irq, enable_irq
import time
import json
import gc

# ============================================================
# FILARPET - ESP32-S3
# CONTROL TERMICO + MOTOR DM542 + LCD + ENCODER + MQTT
# ============================================================

# ============================================================
# 1. CONFIGURACION GENERAL
# ============================================================

ARCHIVO_CONFIG = "filarpet.cfg"

TEMP_MAX_SEGURIDAD = 300

# Interlock Cold Start Prevention: el motor no arranca si el PET esta frio
# o si algun termopar falla. Poner INTERLOCK_ARRANQUE = False SOLO para
# pruebas en banco sin material.
INTERLOCK_ARRANQUE = True
TEMP_MIN_ARRANQUE = 200

PASO_TEMPERATURA = 5
PASO_VELOCIDAD = 10

PID_PERIODO_MS = 2000

# Proteccion contra termopar suelto o resistencia sin respuesta: con la zona
# al 100 %, la temperatura debe subir PROT_SUBIDA_MIN grados cada PROT_TIEMPO_MS.
PROT_TIEMPO_MS = 90000
PROT_SUBIDA_MIN = 5

# DM542 en paso completo: 200 pulsos = 1 vuelta (RPM = Hz * 60 / 200)
PASOS_POR_REV = 200

FRECUENCIA_MIN = 30
FRECUENCIA_MAX = 300

FRECUENCIA_ARRANQUE = 30
PASO_RAMP = 5
TIEMPO_RAMP = 100

# ============================================================
# 2. CONFIGURACION WIFI Y MQTT
# ============================================================

# Credenciales en wifi_config.py (fuera de GitHub). Ver wifi_config.example.py
try:
    from wifi_config import WIFI_SSID, WIFI_PASSWORD
except ImportError:
    WIFI_SSID = "TU_RED"
    WIFI_PASSWORD = "TU_CLAVE"

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "filarpet-esp32s3"

TOPIC_SENSORES = b"extrusora/sensores"
TOPIC_ESTADO = b"extrusora/estado"
TOPIC_COMANDOS = b"extrusora/comandos"

INTERVALO_MQTT = 3000

# ============================================================
# 3. CONFIGURACION ENA DEL DM542
# ============================================================

ENA_HABILITAR = 0
ENA_DESHABILITAR = 1

# ============================================================
# 4. PINES MAX6675
# ============================================================

SCK = Pin(12, Pin.OUT, value=0)
SO = Pin(13, Pin.IN)

CS1 = Pin(10, Pin.OUT, value=1)
CS2 = Pin(11, Pin.OUT, value=1)

# ============================================================
# 5. LCD I2C
# ============================================================

i2c = I2C(0, scl=Pin(9), sda=Pin(8), freq=100000)

LCD_ADDR = 0x27

LCD_RS = 0x01
LCD_EN = 0x04
LCD_BL = 0x08

# ============================================================
# 6. ENCODER HW-040
# ============================================================

enc_clk = Pin(4, Pin.IN, Pin.PULL_UP)
enc_dt = Pin(5, Pin.IN, Pin.PULL_UP)
enc_sw = Pin(6, Pin.IN, Pin.PULL_UP)

# ============================================================
# 7. MOTOR DM542
# ============================================================

pul_pin = Pin(7, Pin.OUT, value=0)
dire = Pin(15, Pin.OUT, value=0)
ena = Pin(16, Pin.OUT, value=ENA_DESHABILITAR)

motor_pwm = None

motor_encendido = False
motor_sentido = 0

frecuencia_objetivo = 30
frecuencia_actual = 0

estado_motor = "APAGADO"
tiempo_motor = time.ticks_ms()

# ============================================================
# 8. SENSOR RPM HC-020K - GPIO14
# ============================================================

rpm_sensor = Pin(14, Pin.IN, Pin.PULL_UP)

PULSOS_POR_REVOLUCION = 20

pulsos_rpm = 0
rpm_actual = 0


def contar_pulso_rpm(pin):
    global pulsos_rpm
    pulsos_rpm += 1


rpm_sensor.irq(trigger=Pin.IRQ_FALLING, handler=contar_pulso_rpm)


def actualizar_rpm():
    global pulsos_rpm, rpm_actual

    estado_irq = disable_irq()
    cantidad = pulsos_rpm
    pulsos_rpm = 0
    enable_irq(estado_irq)

    rpm_actual = (cantidad * 60) // PULSOS_POR_REVOLUCION
    return rpm_actual


# ============================================================
# 9. RELES
# ============================================================

rele1 = Pin(17, Pin.OUT, value=0)
rele2 = Pin(18, Pin.OUT, value=0)

zona1_activa = False
zona2_activa = False

salida1 = False
salida2 = False

rele1.value(0)
rele2.value(0)

# ============================================================
# 10. VARIABLES TERMICAS Y PID
# ============================================================

temp_obj1 = 30
temp_obj2 = 30

temp1 = None
temp2 = None

alarma1 = False
alarma2 = False

# Parametros PID (compartidos para ambas zonas por defecto)
pid_kp = 8.0
pid_ki = 0.3
pid_kd = 2.0

# Estado interno PID zona 1
pid1_integral = 0.0
pid1_error_ant = 0.0
pid1_salida = 0.0

# Estado interno PID zona 2
pid2_integral = 0.0
pid2_error_ant = 0.0
pid2_salida = 0.0

# PWM lento por software para reles
pid1_inicio_periodo = 0
pid2_inicio_periodo = 0

# ============================================================
# 11. LCD
# ============================================================


lcd_ok = True


def lcd_exp(data):
    global lcd_ok
    if not lcd_ok:
        return
    try:
        i2c.writeto(LCD_ADDR, bytes([data]))
    except OSError:
        # LCD no conectada o sin alimentacion: el sistema sigue sin pantalla
        lcd_ok = False
        print("LCD no detectada (I2C 0x27): continuo sin pantalla")


def lcd_pulse(data):
    lcd_exp(data | LCD_EN | LCD_BL)
    time.sleep_us(1)
    lcd_exp((data & ~LCD_EN) | LCD_BL)
    time.sleep_us(50)


def lcd_send(value, mode):
    high = value & 0xF0
    low = (value << 4) & 0xF0
    lcd_pulse(high | mode)
    lcd_pulse(low | mode)


def lcd_cmd(cmd):
    lcd_send(cmd, 0)


def lcd_data(data):
    lcd_send(data, LCD_RS)


def lcd_init():
    time.sleep_ms(50)
    lcd_pulse(0x30)
    time.sleep_ms(5)
    lcd_pulse(0x30)
    time.sleep_us(150)
    lcd_pulse(0x30)
    lcd_pulse(0x20)
    lcd_cmd(0x28)
    lcd_cmd(0x0C)
    lcd_cmd(0x06)
    lcd_cmd(0x01)
    time.sleep_ms(3)


def lcd_linea(fila, texto):
    texto = str(texto)[:16]
    while len(texto) < 16:
        texto += " "
    lcd_cmd(0x80 if fila == 0 else 0xC0)
    for caracter in texto:
        lcd_data(ord(caracter))


def lcd_mostrar(linea1, linea2):
    lcd_linea(0, linea1)
    lcd_linea(1, linea2)


# ============================================================
# 12. CONFIGURACION GUARDADA
# ============================================================


def cargar_config():
    global temp_obj1, temp_obj2
    global frecuencia_objetivo
    global pid_kp, pid_ki, pid_kd

    try:
        with open(ARCHIVO_CONFIG, "r") as archivo:
            datos = json.load(archivo)

        temp_obj1 = int(datos.get("temp_obj1", 30))
        temp_obj2 = int(datos.get("temp_obj2", 30))
        frecuencia_objetivo = int(datos.get("frecuencia_objetivo", 30))
        pid_kp = float(datos.get("pid_kp", 8.0))
        pid_ki = float(datos.get("pid_ki", 0.3))
        pid_kd = float(datos.get("pid_kd", 2.0))

        temp_obj1 = max(0, min(300, temp_obj1))
        temp_obj2 = max(0, min(300, temp_obj2))
        frecuencia_objetivo = max(FRECUENCIA_MIN, min(FRECUENCIA_MAX, frecuencia_objetivo))
        pid_kp = max(0.0, min(50.0, pid_kp))
        pid_ki = max(0.0, min(10.0, pid_ki))
        pid_kd = max(0.0, min(20.0, pid_kd))

        print("Configuracion cargada")

    except Exception as e:
        print("Usando configuracion inicial:", e)


def guardar_config():
    datos = {
        "temp_obj1": temp_obj1,
        "temp_obj2": temp_obj2,
        "frecuencia_objetivo": frecuencia_objetivo,
        "pid_kp": pid_kp,
        "pid_ki": pid_ki,
        "pid_kd": pid_kd
    }

    try:
        with open(ARCHIVO_CONFIG, "w") as archivo:
            json.dump(datos, archivo)
        print("Configuracion guardada")
    except Exception as e:
        print("Error guardando configuracion:", e)


# ============================================================
# 13. LECTURA MAX6675
# ============================================================


def leer_max6675(cs):
    CS1.value(1)
    CS2.value(1)
    cs.value(0)
    time.sleep_us(5)

    dato = 0
    for i in range(16):
        SCK.value(1)
        time.sleep_us(2)
        dato = (dato << 1) | SO.value()
        SCK.value(0)
        time.sleep_us(2)

    cs.value(1)

    if dato & 0x04:
        return None

    temperatura = (dato >> 3) & 0x0FFF
    return temperatura * 0.25


def leer_temperaturas():
    global temp1, temp2
    temp1 = leer_max6675(CS1)
    time.sleep_ms(2)
    temp2 = leer_max6675(CS2)


# ============================================================
# 14. CONTROL TERMICO PID
# ============================================================

INTEGRAL_MAX = 100.0


def calcular_pid(temperatura, objetivo, integral, error_ant):
    error = objetivo - temperatura
    integral += error
    integral = max(-INTEGRAL_MAX, min(INTEGRAL_MAX, integral))
    derivada = error - error_ant
    salida = pid_kp * error + pid_ki * integral + pid_kd * derivada
    salida = max(0.0, min(100.0, salida))
    return salida, integral, error


def aplicar_salidas():
    global salida1, salida2

    if not zona1_activa:
        salida1 = False
    if not zona2_activa:
        salida2 = False

    rele1.value(1 if salida1 else 0)
    rele2.value(1 if salida2 else 0)


def apagar_calefaccion():
    # Solo los pines: salida1/salida2 se conservan para reportarlas por MQTT
    rele1.value(0)
    rele2.value(0)


prot_ref = [None, None]  # (tiempo, temperatura) de referencia por zona


def sin_respuesta_termica(zona, temperatura, salida):
    if salida < 100:
        prot_ref[zona] = None
        return False
    ahora = time.ticks_ms()
    ref = prot_ref[zona]
    if ref is None or temperatura - ref[1] >= PROT_SUBIDA_MIN:
        prot_ref[zona] = (ahora, temperatura)
        return False
    return time.ticks_diff(ahora, ref[0]) >= PROT_TIEMPO_MS


def actualizar_control():
    global salida1, salida2
    global zona1_activa, zona2_activa
    global alarma1, alarma2
    global pid1_integral, pid1_error_ant, pid1_salida
    global pid2_integral, pid2_error_ant, pid2_salida

    # --- ZONA 1 ---
    if not zona1_activa:
        pid1_salida = 0.0
        pid1_integral = 0.0
        pid1_error_ant = 0.0
        prot_ref[0] = None
    elif temp1 is None or temp1 >= TEMP_MAX_SEGURIDAD:
        pid1_salida = 0.0
        pid1_integral = 0.0
        pid1_error_ant = 0.0
        zona1_activa = False
        alarma1 = True
    else:
        alarma1 = False
        pid1_salida, pid1_integral, pid1_error_ant = calcular_pid(
            temp1, temp_obj1, pid1_integral, pid1_error_ant
        )
        if sin_respuesta_termica(0, temp1, pid1_salida):
            print("ZONA 1: la temperatura no sube, calefaccion cortada")
            pid1_salida = 0.0
            zona1_activa = False
            alarma1 = True

    # --- ZONA 2 ---
    if not zona2_activa:
        pid2_salida = 0.0
        pid2_integral = 0.0
        pid2_error_ant = 0.0
        prot_ref[1] = None
    elif temp2 is None or temp2 >= TEMP_MAX_SEGURIDAD:
        pid2_salida = 0.0
        pid2_integral = 0.0
        pid2_error_ant = 0.0
        zona2_activa = False
        alarma2 = True
    else:
        alarma2 = False
        pid2_salida, pid2_integral, pid2_error_ant = calcular_pid(
            temp2, temp_obj2, pid2_integral, pid2_error_ant
        )
        if sin_respuesta_termica(1, temp2, pid2_salida):
            print("ZONA 2: la temperatura no sube, calefaccion cortada")
            pid2_salida = 0.0
            zona2_activa = False
            alarma2 = True


def actualizar_pwm_reles():
    global salida1, salida2
    global pid1_inicio_periodo, pid2_inicio_periodo

    ahora = time.ticks_ms()

    # Zona 1: PWM lento
    dt1 = time.ticks_diff(ahora, pid1_inicio_periodo)
    if dt1 >= PID_PERIODO_MS:
        pid1_inicio_periodo = ahora
        dt1 = 0

    tiempo_on1 = int(pid1_salida * PID_PERIODO_MS / 100.0)
    if zona1_activa and pid1_salida > 0:
        salida1 = dt1 < tiempo_on1
    else:
        salida1 = False

    # Zona 2: PWM lento
    dt2 = time.ticks_diff(ahora, pid2_inicio_periodo)
    if dt2 >= PID_PERIODO_MS:
        pid2_inicio_periodo = ahora
        dt2 = 0

    tiempo_on2 = int(pid2_salida * PID_PERIODO_MS / 100.0)
    if zona2_activa and pid2_salida > 0:
        salida2 = dt2 < tiempo_on2
    else:
        salida2 = False

    aplicar_salidas()


# ============================================================
# 15. CONTROL DE ENA
# ============================================================


def habilitar_driver():
    ena.value(ENA_HABILITAR)
    time.sleep_ms(20)
    print("DM542 HABILITADO")


def deshabilitar_driver():
    ena.value(ENA_DESHABILITAR)
    time.sleep_ms(20)
    print("DM542 DESHABILITADO")


# ============================================================
# 16. CONTROL PWM DEL MOTOR
# ============================================================


def iniciar_pwm(frecuencia):
    global motor_pwm

    frecuencia = int(frecuencia)
    if frecuencia < FRECUENCIA_MIN:
        frecuencia = FRECUENCIA_MIN
    if frecuencia > FRECUENCIA_MAX:
        frecuencia = FRECUENCIA_MAX

    if motor_pwm is None:
        motor_pwm = PWM(pul_pin, freq=frecuencia, duty_u16=32768)
    else:
        motor_pwm.freq(frecuencia)
        motor_pwm.duty_u16(32768)


def detener_pwm():
    global motor_pwm

    if motor_pwm is not None:
        motor_pwm.duty_u16(0)
        motor_pwm.deinit()
        motor_pwm = None

    pul_pin.value(0)


# ============================================================
# 17. SOLICITUD DE ENCENDIDO
# ============================================================


def arranque_permitido():
    """Cold Start Prevention."""
    if not INTERLOCK_ARRANQUE:
        return True
    if temp1 is None or temp2 is None:
        return False
    return temp1 >= TEMP_MIN_ARRANQUE and temp2 >= TEMP_MIN_ARRANQUE


def solicitar_encendido():
    global motor_encendido, estado_motor
    global tiempo_motor, frecuencia_actual

    if estado_motor == "APAGADO":
        if not arranque_permitido():
            print("Arranque BLOQUEADO: PET frio o termopar con falla")
            lcd_mostrar("ARRANQUE BLOQ.", "Material frio")
            time.sleep_ms(1200)
            return
        motor_encendido = True
        frecuencia_actual = FRECUENCIA_ARRANQUE
        dire.value(motor_sentido)
        time.sleep_ms(20)
        habilitar_driver()
        iniciar_pwm(frecuencia_actual)
        estado_motor = "ARRANCANDO"
        tiempo_motor = time.ticks_ms()
        print("Motor arrancando a 30 Hz")


# ============================================================
# 18. SOLICITUD DE APAGADO
# ============================================================


def solicitar_apagado():
    global motor_encendido, estado_motor, tiempo_motor

    if estado_motor != "APAGADO":
        motor_encendido = False
        estado_motor = "DESACELERANDO"
        tiempo_motor = time.ticks_ms()
        print("Parada solicitada")


# ============================================================
# 19. CAMBIO DE SENTIDO
# ============================================================


def solicitar_cambio_sentido():
    global motor_sentido, estado_motor, tiempo_motor

    nuevo_sentido = 1 - motor_sentido

    if motor_encendido:
        motor_sentido = nuevo_sentido
        estado_motor = "DESACELERANDO"
        tiempo_motor = time.ticks_ms()
        print("Cambio de sentido solicitado")
    else:
        motor_sentido = nuevo_sentido
        detener_pwm()
        deshabilitar_driver()
        dire.value(motor_sentido)
        time.sleep_ms(20)
        estado_motor = "APAGADO"
        print("Sentido cambiado con motor detenido")


# ============================================================
# 20. ACTUALIZACION DEL MOTOR
# ============================================================


def actualizar_motor():
    global frecuencia_actual, estado_motor, tiempo_motor

    ahora = time.ticks_ms()

    if time.ticks_diff(ahora, tiempo_motor) < TIEMPO_RAMP:
        return

    tiempo_motor = ahora

    if estado_motor == "ARRANCANDO":
        if frecuencia_actual < frecuencia_objetivo:
            frecuencia_actual += PASO_RAMP
            if frecuencia_actual > frecuencia_objetivo:
                frecuencia_actual = frecuencia_objetivo
            iniciar_pwm(frecuencia_actual)
        else:
            estado_motor = "FUNCIONANDO"
            print("Motor a velocidad objetivo")

    elif estado_motor == "FUNCIONANDO":
        if not motor_encendido:
            estado_motor = "DESACELERANDO"
        elif frecuencia_actual < frecuencia_objetivo:
            frecuencia_actual += PASO_RAMP
            if frecuencia_actual > frecuencia_objetivo:
                frecuencia_actual = frecuencia_objetivo
            iniciar_pwm(frecuencia_actual)
        elif frecuencia_actual > frecuencia_objetivo:
            frecuencia_actual -= PASO_RAMP
            if frecuencia_actual < frecuencia_objetivo:
                frecuencia_actual = frecuencia_objetivo
            iniciar_pwm(frecuencia_actual)

    elif estado_motor == "DESACELERANDO":
        if frecuencia_actual > FRECUENCIA_MIN:
            frecuencia_actual -= PASO_RAMP
            if frecuencia_actual < FRECUENCIA_MIN:
                frecuencia_actual = FRECUENCIA_MIN
            iniciar_pwm(frecuencia_actual)
        else:
            detener_pwm()
            frecuencia_actual = 0
            deshabilitar_driver()

            if motor_encendido:
                dire.value(motor_sentido)
                time.sleep_ms(20)
                habilitar_driver()
                frecuencia_actual = FRECUENCIA_ARRANQUE
                iniciar_pwm(frecuencia_actual)
                estado_motor = "ARRANCANDO"
                print("Motor reiniciado en nuevo sentido")
            else:
                estado_motor = "APAGADO"
                print("Motor detenido y eje liberado")


# ============================================================
# 21. ENCODER
# ============================================================

estado_encoder = (enc_clk.value() << 1) | enc_dt.value()

pasos_encoder = 0

tabla_encoder = {
    (0, 1): -1, (1, 3): -1, (3, 2): -1, (2, 0): -1,
    (1, 0): 1, (3, 1): 1, (2, 3): 1, (0, 2): 1
}


def leer_encoder():
    global estado_encoder, pasos_encoder

    nuevo = (enc_clk.value() << 1) | enc_dt.value()

    if nuevo != estado_encoder:
        pasos_encoder += tabla_encoder.get((estado_encoder, nuevo), 0)
        estado_encoder = nuevo

        if pasos_encoder >= 4:
            pasos_encoder = 0
            return 1
        if pasos_encoder <= -4:
            pasos_encoder = 0
            return -1

    return 0


# ============================================================
# 22. MENU
# ============================================================

opciones = [
    "Temperaturas",
    "Ajustar Z1",
    "Ajustar Z2",
    "Activar Z1",
    "Activar Z2",
    "PID Kp",
    "PID Ki",
    "PID Kd",
    "Motor ON/OFF",
    "Velocidad motor",
    "Sentido motor",
    "Estado sistema"
]

menu_pos = 0
pantalla = "MENU"
valor_edicion = 0
valor_edicion_f = 0.0


def mostrar_menu():
    linea1 = ">" + opciones[menu_pos]
    linea2 = opciones[(menu_pos + 1) % len(opciones)]
    lcd_mostrar(linea1, linea2)


# ============================================================
# 23. PANTALLAS
# ============================================================


def mostrar_temperaturas():
    t1 = "--" if temp1 is None else str(round(temp1, 1))
    t2 = "--" if temp2 is None else str(round(temp2, 1))
    p1 = int(pid1_salida)
    p2 = int(pid2_salida)
    lcd_mostrar(
        "Z1:" + t1 + " Z2:" + t2,
        "PID:%d%%/%d%% " % (p1, p2)
    )


def mostrar_estado():
    p1 = int(pid1_salida)
    p2 = int(pid2_salida)
    motor_txt = "ON" if motor_encendido else "OF"
    w = "W" if mqtt_ok else ""
    lcd_mostrar(
        "P:%d%%/%d%% %s %s" % (p1, p2, motor_txt, w),
        "RPM:%d F:%dHz" % (rpm_actual, frecuencia_actual)
    )


def hz_a_rpm(hz):
    return int(hz * 60 / PASOS_POR_REV)


def mostrar_motor():
    sentido_txt = "DER" if motor_sentido == 0 else "IZQ"
    lcd_mostrar(
        "Motor:" + estado_motor,
        "RPM:" + str(rpm_actual) + " SP" + str(hz_a_rpm(frecuencia_objetivo)) + " " + sentido_txt
    )


# ============================================================
# 24. ENTRAR EN OPCIONES
# ============================================================


def entrar_opcion():
    global pantalla, valor_edicion
    global zona1_activa, zona2_activa
    global salida1, salida2

    opcion = opciones[menu_pos]

    if opcion == "Temperaturas":
        pantalla = "TEMP"
    elif opcion == "Ajustar Z1":
        valor_edicion = temp_obj1
        pantalla = "EDIT_Z1"
    elif opcion == "Ajustar Z2":
        valor_edicion = temp_obj2
        pantalla = "EDIT_Z2"
    elif opcion == "PID Kp":
        valor_edicion_f = pid_kp
        pantalla = "EDIT_KP"
    elif opcion == "PID Ki":
        valor_edicion_f = pid_ki
        pantalla = "EDIT_KI"
    elif opcion == "PID Kd":
        valor_edicion_f = pid_kd
        pantalla = "EDIT_KD"
    elif opcion == "Activar Z1":
        zona1_activa = not zona1_activa
        if not zona1_activa:
            salida1 = False
        aplicar_salidas()
        publicar_estado()
        print("Zona 1:", zona1_activa)
    elif opcion == "Activar Z2":
        zona2_activa = not zona2_activa
        if not zona2_activa:
            salida2 = False
        aplicar_salidas()
        publicar_estado()
        print("Zona 2:", zona2_activa)
    elif opcion == "Motor ON/OFF":
        if motor_encendido:
            solicitar_apagado()
        else:
            solicitar_encendido()
        publicar_estado()
    elif opcion == "Velocidad motor":
        valor_edicion = frecuencia_objetivo
        pantalla = "EDIT_VEL"
    elif opcion == "Sentido motor":
        solicitar_cambio_sentido()
        publicar_estado()
    elif opcion == "Estado sistema":
        pantalla = "ESTADO"


# ============================================================
# 25. EDICION DE PARAMETROS
# ============================================================


def modificar_edicion(cambio):
    global valor_edicion, valor_edicion_f

    if pantalla == "EDIT_Z1" or pantalla == "EDIT_Z2":
        valor_edicion += cambio * PASO_TEMPERATURA
        valor_edicion = max(0, min(300, valor_edicion))
    elif pantalla == "EDIT_VEL":
        valor_edicion += cambio * PASO_VELOCIDAD
        valor_edicion = max(FRECUENCIA_MIN, min(FRECUENCIA_MAX, valor_edicion))
    elif pantalla == "EDIT_KP":
        valor_edicion_f += cambio * 0.5
        valor_edicion_f = max(0.0, min(50.0, valor_edicion_f))
    elif pantalla == "EDIT_KI":
        valor_edicion_f += cambio * 0.1
        valor_edicion_f = max(0.0, min(10.0, valor_edicion_f))
        valor_edicion_f = round(valor_edicion_f, 1)
    elif pantalla == "EDIT_KD":
        valor_edicion_f += cambio * 0.5
        valor_edicion_f = max(0.0, min(20.0, valor_edicion_f))


def confirmar_edicion():
    global temp_obj1, temp_obj2
    global frecuencia_objetivo
    global pid_kp, pid_ki, pid_kd
    global pantalla

    if pantalla == "EDIT_Z1":
        temp_obj1 = valor_edicion
    elif pantalla == "EDIT_Z2":
        temp_obj2 = valor_edicion
    elif pantalla == "EDIT_VEL":
        frecuencia_objetivo = valor_edicion
    elif pantalla == "EDIT_KP":
        pid_kp = valor_edicion_f
    elif pantalla == "EDIT_KI":
        pid_ki = valor_edicion_f
    elif pantalla == "EDIT_KD":
        pid_kd = valor_edicion_f

    guardar_config()
    publicar_estado()
    pantalla = "MENU"


def mostrar_edicion():
    if pantalla == "EDIT_Z1":
        lcd_mostrar("Temperatura Z1", str(valor_edicion) + " C")
    elif pantalla == "EDIT_Z2":
        lcd_mostrar("Temperatura Z2", str(valor_edicion) + " C")
    elif pantalla == "EDIT_VEL":
        lcd_mostrar("Velocidad motor", str(hz_a_rpm(valor_edicion)) + " RPM")
    elif pantalla == "EDIT_KP":
        lcd_mostrar("PID Kp", str(valor_edicion_f))
    elif pantalla == "EDIT_KI":
        lcd_mostrar("PID Ki", str(valor_edicion_f))
    elif pantalla == "EDIT_KD":
        lcd_mostrar("PID Kd", str(valor_edicion_f))


# ============================================================
# 26. BOTON DEL ENCODER
# ============================================================

ultimo_estado_boton = 1
inicio_boton = 0
boton_pulsado = False
evento_corto = False
evento_largo = False
largo_generado = False


def leer_boton():
    global ultimo_estado_boton, inicio_boton
    global boton_pulsado, evento_corto
    global evento_largo, largo_generado

    ahora = time.ticks_ms()
    lectura = enc_sw.value()

    evento_corto = False
    evento_largo = False

    if lectura != ultimo_estado_boton:
        time.sleep_ms(20)
        if enc_sw.value() == lectura:
            ultimo_estado_boton = lectura
            if lectura == 0:
                boton_pulsado = True
                inicio_boton = ahora
                largo_generado = False
            else:
                if boton_pulsado and not largo_generado:
                    evento_corto = True
                boton_pulsado = False

    if boton_pulsado and not largo_generado:
        if time.ticks_diff(ahora, inicio_boton) >= 1000:
            evento_largo = True
            largo_generado = True


# ============================================================
# 27. WIFI Y MQTT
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
            print("Conectando a WiFi:", WIFI_SSID)
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)
            for _ in range(40):
                if wlan.isconnected():
                    break
                time.sleep_ms(250)
        wifi_ok = wlan.isconnected()
        if wifi_ok:
            print("WiFi OK:", wlan.ifconfig()[0])
        else:
            print("WiFi FALLO")
        gc.collect()
    except Exception as e:
        print("WiFi error:", e)
        wifi_ok = False


def on_mqtt_message(topic, msg):
    global zona1_activa, zona2_activa
    global salida1, salida2
    global temp_obj1, temp_obj2
    global frecuencia_objetivo
    global pid_kp, pid_ki, pid_kd

    try:
        data = json.loads(msg)
        accion = data.get("action")

        if accion == "set_cal1":
            zona1_activa = bool(data.get("value"))
            if not zona1_activa:
                salida1 = False
            aplicar_salidas()

        elif accion == "set_cal2":
            zona2_activa = bool(data.get("value"))
            if not zona2_activa:
                salida2 = False
            aplicar_salidas()

        elif accion == "set_temp1":
            temp_obj1 = max(0, min(TEMP_MAX_SEGURIDAD, int(data.get("value", 30))))
            guardar_config()

        elif accion == "set_temp2":
            temp_obj2 = max(0, min(TEMP_MAX_SEGURIDAD, int(data.get("value", 30))))
            guardar_config()

        elif accion == "set_velocidad":
            frecuencia_objetivo = max(FRECUENCIA_MIN, min(FRECUENCIA_MAX, int(data.get("value", 30))))
            guardar_config()

        elif accion == "set_pid_kp":
            pid_kp = max(0.0, min(50.0, float(data.get("value", 8.0))))
            guardar_config()

        elif accion == "set_pid_ki":
            pid_ki = max(0.0, min(10.0, float(data.get("value", 0.3))))
            guardar_config()

        elif accion == "set_pid_kd":
            pid_kd = max(0.0, min(20.0, float(data.get("value", 2.0))))
            guardar_config()

        elif accion == "set_motor":
            if bool(data.get("value")):
                solicitar_encendido()
            else:
                solicitar_apagado()

        elif accion == "set_sentido":
            solicitar_cambio_sentido()

        elif accion == "emergency_stop":
            zona1_activa = False
            zona2_activa = False
            salida1 = False
            salida2 = False
            aplicar_salidas()
            solicitar_apagado()

        publicar_estado()

    except Exception as e:
        print("MQTT cmd error:", e)


def conectar_mqtt():
    global mqtt_client, mqtt_ok
    try:
        from umqtt.simple import MQTTClient
        mqtt_client = MQTTClient(MQTT_CLIENT_ID, MQTT_BROKER, port=MQTT_PORT)
        mqtt_client.set_callback(on_mqtt_message)
        mqtt_client.connect()
        mqtt_client.subscribe(TOPIC_COMANDOS)
        mqtt_ok = True
        print("MQTT conectado a", MQTT_BROKER)
    except Exception as e:
        print("MQTT error:", e)
        mqtt_ok = False


def publicar_sensores():
    if not mqtt_ok or not mqtt_client:
        return
    try:
        t1 = temp1 if temp1 is not None else 0
        t2 = temp2 if temp2 is not None else 0
        payload = json.dumps({
            "temp1": round(t1, 1),
            "temp2": round(t2, 1),
            "rpm": rpm_actual,
            "temp_obj1": temp_obj1,
            "temp_obj2": temp_obj2,
            "frecuencia": frecuencia_actual,
            "pid1": round(pid1_salida, 1),
            "pid2": round(pid2_salida, 1),
        })
        mqtt_client.publish(TOPIC_SENSORES, payload)
    except:
        pass


def publicar_estado():
    if not mqtt_ok or not mqtt_client:
        return
    try:
        payload = json.dumps({
            "motor": motor_encendido,
            "cal1": salida1,
            "cal2": salida2,
            "zona1": zona1_activa,
            "zona2": zona2_activa,
            "velocidad": frecuencia_objetivo,
            "estado_motor": estado_motor,
            "sentido": motor_sentido,
            "alarma1": alarma1,
            "alarma2": alarma2,
            "temp_obj1": temp_obj1,
            "temp_obj2": temp_obj2,
            "pid_kp": pid_kp,
            "pid_ki": pid_ki,
            "pid_kd": pid_kd,
            "arranque_ok": arranque_permitido(),
        })
        mqtt_client.publish(TOPIC_ESTADO, payload)
    except:
        pass


def reconectar_mqtt():
    global mqtt_ok
    try:
        mqtt_client.connect()
        mqtt_client.subscribe(TOPIC_COMANDOS)
        mqtt_ok = True
        print("MQTT reconectado")
    except:
        mqtt_ok = False


# ============================================================
# 28. INICIALIZACION SEGURA
# ============================================================

detener_pwm()
deshabilitar_driver()

motor_encendido = False
frecuencia_actual = 0
estado_motor = "APAGADO"
dire.value(motor_sentido)

zona1_activa = False
zona2_activa = False
salida1 = False
salida2 = False
rele1.value(0)
rele2.value(0)

cargar_config()

lcd_init()

pid1_inicio_periodo = time.ticks_ms()
pid2_inicio_periodo = time.ticks_ms()

lcd_mostrar("FILARPET PID", "Iniciando...")
time.sleep_ms(1000)

lcd_mostrar("WiFi:", WIFI_SSID[:10])
conectar_wifi()

if wifi_ok:
    lcd_mostrar("WiFi OK", "Conectando MQTT")
    time.sleep_ms(500)
    conectar_mqtt()
    lcd_mostrar("MQTT " + ("OK" if mqtt_ok else "FALLO"), "")
else:
    lcd_mostrar("WiFi FALLO", "Modo offline")

time.sleep_ms(1000)

lcd_mostrar("Z1 OFF  Z2 OFF", "Motor deshabil.")
time.sleep_ms(1000)

pantalla = "MENU"
mostrar_menu()

print("--------------------------------")
print("FILARPET INICIADO")
print("WiFi:", "OK" if wifi_ok else "FALLO")
print("MQTT:", "OK" if mqtt_ok else "FALLO")
print("ZONA 1: DESHABILITADA")
print("ZONA 2: DESHABILITADA")
print("MOTOR: APAGADO")
print("DM542: DESHABILITADO")
print("GPIO7 PUL:", pul_pin.value())
print("GPIO15 DIR:", dire.value())
print("GPIO16 ENA:", ena.value())
print("GPIO17 RELE:", rele1.value())
print("GPIO18 RELE:", rele2.value())
print("--------------------------------")

# ============================================================
# 29. BUCLE PRINCIPAL
# ============================================================

ultima_lectura = time.ticks_ms()
ultima_pantalla = time.ticks_ms()
ultima_rpm = time.ticks_ms()
ultimo_mqtt = time.ticks_ms()
ultimo_reconectar = time.ticks_ms()

try:
    while True:

        ahora = time.ticks_ms()

        actualizar_motor()

        cambio = leer_encoder()

        if cambio != 0:
            if pantalla == "MENU":
                menu_pos += cambio
                menu_pos %= len(opciones)
                mostrar_menu()
            elif pantalla.startswith("EDIT"):
                modificar_edicion(cambio)
                mostrar_edicion()

        leer_boton()

        if evento_largo:
            if pantalla != "MENU":
                pantalla = "MENU"
                mostrar_menu()
        elif evento_corto:
            if pantalla == "MENU":
                entrar_opcion()
                if pantalla == "TEMP":
                    mostrar_temperaturas()
                elif pantalla == "ESTADO":
                    mostrar_estado()
                elif pantalla.startswith("EDIT"):
                    mostrar_edicion()
                else:
                    mostrar_menu()
            elif pantalla.startswith("EDIT"):
                confirmar_edicion()
                mostrar_menu()
            elif pantalla == "TEMP" or pantalla == "ESTADO":
                pantalla = "MENU"
                mostrar_menu()

        actualizar_pwm_reles()

        if time.ticks_diff(ahora, ultima_lectura) >= 1000:
            ultima_lectura = ahora
            leer_temperaturas()
            actualizar_control()
            # Interlock en marcha: falla de termopar -> detener motor
            if INTERLOCK_ARRANQUE and motor_encendido and (temp1 is None or temp2 is None):
                print("Termopar con falla: parando motor")
                solicitar_apagado()

        if time.ticks_diff(ahora, ultima_rpm) >= 1000:
            ultima_rpm = ahora
            actualizar_rpm()

        # Comandos MQTT: revisar en cada vuelta para no perder mensajes seguidos
        if mqtt_ok:
            try:
                mqtt_client.check_msg()
            except:
                mqtt_ok = False
                print("MQTT desconectado")

        if time.ticks_diff(ahora, ultimo_mqtt) >= INTERVALO_MQTT:
            ultimo_mqtt = ahora
            if mqtt_ok:
                apagar_calefaccion()
                try:
                    publicar_sensores()
                    publicar_estado()
                except:
                    mqtt_ok = False
                    print("MQTT desconectado")
                    gc.collect()

        if not mqtt_ok:
            if time.ticks_diff(ahora, ultimo_reconectar) >= 15000:
                ultimo_reconectar = ahora
                apagar_calefaccion()
                try:
                    import network
                    wlan = network.WLAN(network.STA_IF)
                    if not wlan.isconnected():
                        wifi_ok = False
                        print("WiFi caido: reconectando", WIFI_SSID)
                        conectar_wifi()
                    else:
                        wifi_ok = True
                except Exception as e:
                    print("WiFi error:", e)
                if wifi_ok:
                    conectar_mqtt() if mqtt_client is None else reconectar_mqtt()

        if time.ticks_diff(ahora, ultima_pantalla) >= 500:
            ultima_pantalla = ahora
            if pantalla == "TEMP":
                mostrar_temperaturas()
            elif pantalla == "ESTADO":
                mostrar_estado()
            elif pantalla == "MOTOR":
                mostrar_motor()

        time.sleep_ms(5)

finally:
    apagar_calefaccion()
    detener_pwm()
    ena.value(ENA_DESHABILITAR)
    print("Programa detenido: calefaccion y motor apagados")
