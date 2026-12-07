# FilaRPET - Sensores, actuadores y conexiones

Fuente: esquemático del informe (Figura 2) y firmware `main.py`. Hay diferencias entre ambos señaladas abajo.

## Sensores
### Termopares tipo K con MAX6675 (x2)
- Función: medir la temperatura del cañón (zona 1) y de la boquilla (zona 2).
- El MAX6675 convierte la señal a digital de 12 bits con compensación de unión fría; resolución de 0,25 °C; unidad: °C.
- Bus SPI por software: SCK GPIO12, SO GPIO13, CS1 GPIO10 (zona 1), CS2 GPIO11 (zona 2).
- Lectura cada 1 s. Si el bit D2 del dato está en 1, el termopar está desconectado y la lectura es None.
- Límite de seguridad de 300 °C: la zona se desactiva y genera alarma.

### Sensor óptico de RPM
- El informe lo llama FC-03 con disco ranurado (salida digital DO a 3,3 V); los comentarios del firmware lo llaman HC-020K.
- Se lee por interrupción de flanco descendente y se cuenta durante 1 s: RPM = pulsos × 60 / pulsos por vuelta. El firmware supone 20 pulsos por vuelta (valor inicial, por verificar con el disco real).
- Pin: GPIO14 en el firmware; GPIO7 en el esquemático del informe. Discrepancia pendiente de resolver.
- Estado: la lectura de RPM ha devuelto 0 con el motor en marcha; está pendiente de diagnóstico.

### Encoder rotativo HW-040
- Navegación del menú local y ajuste de parámetros. Pines: CLK GPIO4, DT GPIO5, SW GPIO6. Pulsación corta confirma, pulsación larga (1 s) vuelve al menú.

## Actuadores
### Motor Nema 23 con driver DM542
- Mueve el tornillo extrusor. El driver recibe PUL (pulsos), DIR GPIO15 y ENA GPIO16 (la etapa con optoacoplador invierte la lógica: ENA habilitar = 0, deshabilitar = 1).
- Pin PUL: GPIO7 en el firmware; GPIO14 en el esquemático (discrepancia pendiente).
- Frecuencia de 30 a 300 Hz con rampa de 5 Hz cada 100 ms. Con el driver en paso completo (200 pasos por vuelta): RPM = Hz × 60 / 200, es decir 9 a 90 RPM.
- Bloqueo de arranque en frío: el motor no arranca si alguna zona está por debajo de 200 °C o si un termopar falla; si el termopar falla con el motor en marcha, se detiene. Umbral ajustable en el firmware (TEMP_MIN_ARRANQUE). Implementado el 6 de diciembre de 2026; pendiente de prueba con el equipo.

### Relés de calefacción (x2)
- Relés Omron G5CLE-14-DC5 (bobina de 5 V) en GPIO17 (zona 1) y GPIO18 (zona 2); conmutan los 24 V hacia las resistencias calefactoras de 24 V (banda del cañón y resistencia de boquilla).
- Control PID por zona con salida proporcional en el tiempo, periodo de 2 s, anti-windup de ±100. Ganancias iniciales: Kp 8,0, Ki 0,3 y Kd 2,0, ajustables desde la LCD y la web.

### Pantalla LCD 16x2 con I2C
- Dirección 0x27, SDA GPIO8, SCL GPIO9. Si no está conectada, el firmware continúa sin pantalla.

## Alimentación
Fuente conmutada de 24 VDC con fusible F1 y diodo D1; regulador LM2596 entrega 5 V al ESP32-S3, que genera los 3,3 V de la lógica.

## Tabla de pines (firmware)
| GPIO | Función |
|---|---|
| 4, 5, 6 | Encoder CLK, DT, SW |
| 7 | PUL del DM542 (firmware) |
| 8, 9 | LCD SDA, SCL |
| 10, 11 | CS1, CS2 de los MAX6675 |
| 12, 13 | SCK, SO del SPI |
| 14 | Sensor de RPM (firmware) |
| 15 | DIR del DM542 |
| 16 | ENA del DM542 |
| 17, 18 | Relés de calefacción 1 y 2 |

## Entrada y respuesta (demostración)
- Con la zona 1 en 175 °C y setpoint de 230 °C, el error es 55 °C y la salida PID se satura al 100 %: el relé queda encendido todo el periodo de 2 s. Al acercarse al setpoint la salida disminuye y el relé se enciende solo una parte del periodo. Cálculo: salida = Kp·error + Ki·integral + Kd·derivada, limitada a 0-100 %.
- Con el motor apagado y las zonas frías, la orden de encender el motor se rechaza por el bloqueo de arranque en frío y la LCD muestra "ARRANQUE BLOQ.".
