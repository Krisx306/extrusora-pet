# FilarPET - Sensores y Actuadores

## Sensores

### Termocupla Tipo K + MAX6675 (x2)
- **Funcion**: Medir temperatura de las zonas de calefaccion.
- **Rango**: 0 a 1024 grados Celsius.
- **Resolucion**: 0.25 grados C (12 bits).
- **Comunicacion**: SPI bit-banged (no hardware SPI).
- **Pines ESP32-S3**: SCK=GPIO12, SO=GPIO13, CS1=GPIO10 (zona 1 canon), CS2=GPIO11 (zona 2 boquilla).
- **Conexion**: La termocupla tipo K se conecta directamente al modulo MAX6675. El MAX6675 digitaliza la senal y la entrega por SPI.
- **Frecuencia de lectura**: cada 1 segundo en el firmware.
- **Deteccion de falla**: si el bit D2 del dato SPI esta en 1, la termocupla esta desconectada (lectura None).
- **Unidad de medida**: grados Celsius.

### Sensor Optico HC-020K (RPM)
- **Funcion**: Medir velocidad de rotacion del motor extrusor.
- **Principio**: Disco ranurado que interrumpe un haz infrarrojo. Cada ranura genera un pulso.
- **Pulsos por revolucion**: 20 (disco de 20 ranuras).
- **Pin ESP32-S3**: GPIO14, configurado con PULL_UP.
- **Lectura**: Por interrupcion IRQ_FALLING. Se desactivan interrupciones (disable_irq) para leer el contador de forma atomica.
- **Calculo**: RPM = (pulsos_en_1_segundo * 60) / PULSOS_POR_REVOLUCION.
- **Frecuencia de actualizacion**: cada 1 segundo.
- **Unidad de medida**: revoluciones por minuto (RPM).

### Encoder Rotativo HW-040
- **Funcion**: Interfaz de usuario local para navegacion de menus y ajuste de parametros.
- **Pines ESP32-S3**: CLK=GPIO4, DT=GPIO5, SW=GPIO6 (boton).
- **Decodificacion**: Tabla de transiciones de cuadratura (4 estados). Se acumulan 4 pasos para generar 1 incremento o decremento, eliminando rebotes.
- **Boton**: Lectura por polling con debounce de 20 ms. Pulsacion corta (menos de 1 segundo) para seleccionar/confirmar. Pulsacion larga (1 segundo o mas) para volver al menu.
- **No se publica por MQTT**: es solo interfaz local.

## Actuadores

### Motor Paso a Paso Nema 23 + Driver DM542
- **Funcion**: Girar el tornillo extrusor para empujar el PET fundido a traves de la boquilla.
- **Motor**: Nema 23, 200 pasos por revolucion, 2.5 A por fase.
- **Driver**: DM542, configurado por microinterruptores para la corriente y los micropasos.
- **Control**: PWM generado por ESP32-S3 en GPIO7 (PUL). Duty cycle 50% (duty_u16=32768).
- **Frecuencia**: Variable de 30 a 300 Hz (pasos por segundo).
- **Direccion**: GPIO15 (DIR). 0=derecha, 1=izquierda.
- **Habilitacion**: GPIO16 (ENA). Logica invertida por circuito PS2501-4 + PN2222. ENA_HABILITAR=0, ENA_DESHABILITAR=1.
- **Rampa de aceleracion**: Desde 30 Hz, incrementos de 5 Hz cada 100 ms hasta la frecuencia objetivo.
- **Rampa de desaceleracion**: Decrementos de 5 Hz cada 100 ms hasta 30 Hz, luego parada completa.
- **Cambio de sentido**: Desacelera a 30 Hz, para, cambia DIR, reacelera.
- **Seguridad**: Al detener, se deshabilita el driver (ENA=1) para liberar el eje y evitar sobrecalentamiento.

### Reles de Calefaccion (x2)
- **Funcion**: Encender y apagar las resistencias de calefaccion de cada zona.
- **Pines ESP32-S3**: Rele zona 1 = GPIO17, Rele zona 2 = GPIO18.
- **Logica**: HIGH (1) = encendido, LOW (0) = apagado.
- **Resistencias**: 200W cada una, alimentadas a 220V AC (controladas por rele).
- **Control**: PID con salida PWM proporcional en tiempo. Periodo de 2 segundos. La salida PID (0-100%) determina el tiempo de encendido del rele dentro de cada periodo. Parametros por defecto: Kp=8.0, Ki=0.3, Kd=2.0. Anti-windup con limite integral de 100.0.

### LCD 16x2 con I2C (PCF8574)
- **Funcion**: Mostrar informacion del sistema y menus al operador.
- **Direccion I2C**: 0x27.
- **Pines ESP32-S3**: SDA=GPIO8, SCL=GPIO9. Frecuencia I2C: 100 kHz.
- **Contenido**: 10 pantallas distintas (menu, temperaturas, ajustes, estado, motor, etc.).

## Tabla de Pines GPIO del ESP32-S3

| GPIO | Componente | Funcion |
|---|---|---|
| 4 | Encoder HW-040 | CLK (reloj) |
| 5 | Encoder HW-040 | DT (datos) |
| 6 | Encoder HW-040 | SW (boton) |
| 7 | DM542 | PUL (pulsos PWM) |
| 8 | LCD 16x2 | SDA (I2C) |
| 9 | LCD 16x2 | SCL (I2C) |
| 10 | MAX6675 #1 | CS1 (zona 1 canon) |
| 11 | MAX6675 #2 | CS2 (zona 2 boquilla) |
| 12 | MAX6675 | SCK (reloj SPI) |
| 13 | MAX6675 | SO (datos SPI) |
| 14 | HC-020K | Senal RPM |
| 15 | DM542 | DIR (direccion) |
| 16 | DM542 | ENA (habilitacion) |
| 17 | Rele | Calefaccion zona 1 |
| 18 | Rele | Calefaccion zona 2 |

## Demostracion de Entrada-Salida

### Ejemplo 1: Control termico PID
- **Entrada**: Termocupla zona 1 mide 175 grados C. Objetivo configurado: 230 grados C. PID Kp=8.0, Ki=0.3, Kd=2.0.
- **Logica**: Error = 230 - 175 = 55. El PID calcula salida = Kp*error + Ki*integral + Kd*derivada. Con error grande, la salida se satura en 100%.
- **Salida**: Rele zona 1 permanece encendido el 100% del periodo de 2 segundos (2000 ms ON, 0 ms OFF).
- **Resultado**: A medida que la temperatura se acerca al objetivo, la salida PID disminuye. A 225 grados C, la salida puede ser 40%, lo que significa 800 ms ON y 1200 ms OFF por periodo, logrando un control suave sin oscilaciones.

### Ejemplo 2: Motor extrusor
- **Entrada**: Operador selecciona "Motor ON/OFF" en el menu y pulsa el encoder.
- **Logica**: El firmware establece la frecuencia de arranque (30 Hz), habilita el driver (ENA=0), inicia PWM.
- **Salida**: GPIO7 genera pulsos a 30 Hz. Cada 100 ms la frecuencia sube 5 Hz hasta alcanzar el objetivo (ej: 150 Hz).
- **Resultado**: El motor gira progresivamente mas rapido, el sensor HC-020K mide las RPM y se publican por MQTT.
