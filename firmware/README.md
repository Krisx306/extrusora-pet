# Firmware ESP32 — Extrusora PET

Este directorio contiene el firmware del controlador de la extrusora de filamento PET, montado sobre un **ESP32-WROOM-32**. Gestiona dos zonas de calentamiento (con relés independientes), el motor de extrusión (driver de pasos DM542), la pantalla OLED con menú local, y la comunicación bidireccional con el [panel web](https://extrusora-pet.onrender.com).

## Archivos

### `firmware.ino`
Versión alternativa escrita en **Arduino/C++** (en vez de MicroPython), de una etapa anterior del proyecto (motor por relé simple, un solo termopar MAX6675). No refleja el hardware actual y no es la versión que se está usando — el desarrollo activo es la carpeta `micropython/`. Se conserva solo como referencia histórica.

### `micropython/` — firmware activo

Esta es la versión que corre en la ESP32 física. Cuando la ESP32 arranca, MicroPython ejecuta automáticamente `boot.py` y luego `main.py` — por eso esos dos nombres de archivo son fijos y no se pueden cambiar sin romper el arranque.

| Archivo | Para qué sirve |
|---|---|
| **`main.py`** | Firmware principal y **versión vigente**. Contiene todo el programa: menú OLED con encoder, control de los dos relés de calefacción y del motor (vía PWM al driver DM542), envío del estado completo al servidor web cada 3 segundos, y recepción/ejecución de comandos remotos (encender/apagar cada zona, cambiar temperaturas objetivo, cambiar velocidad, paro de emergencia). Es el único archivo que se debe modificar para cambiar el comportamiento del sistema. |
| **`boot.py`** | Script que MicroPython ejecuta automáticamente al encender la ESP32, antes de `main.py`. Actualmente está vacío (`pass`); existe solo porque MicroPython lo busca por convención. |
| **`sensores.py`** | Módulo con las funciones de lectura de los sensores físicos: `leer_temp()` (termistor NTC 100K de zona 1, leído por ADC con ecuación Beta) y `leer_rpm()` (sensor infrarrojo FC-03, cuenta pulsos por interrupción en un disco de 20 ranuras). `main.py` lo importa y llama estas funciones cada 500 ms. |
| **`ssd1306.py`** | Driver de la pantalla OLED SSD1306 (128x64, I2C). Librería de terceros que expone los comandos básicos de dibujo (`fill`, `text`, `show`) que usa `main.py` para pintar los menús. No se modifica. |
| **`test_oled.py`** | Script de diagnóstico independiente, sin relación con `main.py`. Solo enciende la pantalla y escribe "HOLA MUNDO" — útil para verificar que el cableado I2C de la OLED está bien conectado antes de subir el firmware completo. |

### `micropython/versiones_anteriores/` — prototipos archivados

Versiones antiguas del firmware, ya reemplazadas por `main.py`. Se conservan solo como referencia histórica del desarrollo; **no se deben subir a la ESP32**.

| Archivo | Qué era |
|---|---|
| `v1_oled_basico.py` (antes `EXTRUSORA_1.py`) | Primer prototipo: solo menú en la pantalla OLED con el encoder. Sin WiFi, sin relés, sin comunicación con la web. |
| `v2_wifi_basico.py` (antes `EXTRUSORA_2.py`) | Segundo prototipo: agregó conexión WiFi y envío de datos al servidor, pero de forma unidireccional (la ESP32 solo enviaba, no recibía comandos) y sin lectura de sensores reales. |
| `wifi_helper_obsoleto.py` (antes `wifi_web.py`) | Módulo suelto con funciones de conexión WiFi y envío HTTP, pensado para importarse desde el firmware principal. Quedó obsoleto porque esa misma lógica (`conectar_wifi()`, `enviar_web()`) se integró directamente dentro de `main.py`. |

## Mapeo de pines (ESP32-WROOM-32)

| Función | GPIO |
|---|---|
| OLED SDA | 21 |
| OLED SCL | 22 |
| HW-040 CLK | 18 |
| HW-040 DT | 19 |
| HW-040 SW | 5 |
| DM542 PUL | 25 |
| DM542 DIR | 26 |
| DM542 ENA | 27 |
| Relé calefacción zona 1 | 32 |
| Relé calefacción zona 2 | 33 |
| Termistor NTC 100K (zona 1) | 35 (ADC1) |
| FC-03 RPM | 34 (ADC1, solo entrada) |

El termistor no usa los pines que antes ocupaba el MAX6675 (16/17/23): ninguno de esos GPIO tiene entrada analógica en el ESP32-WROOM-32, así que la lectura por ADC se movió a GPIO35, que sí es un canal ADC1 libre.

## Flujo de comunicación (resumen)

```
main.py  --POST estado-->  Flask (Render)  --commands-->  main.py
   |                                                          |
   +--> sensores.py (NTC 100K + FC-03)                        |
   +--> ssd1306.py (dibuja menú)                               |
   +--> relés zona 1/2 + PWM al DM542  <---- ejecuta comandos -+
```

Repositorio dedicado al firmware: [github.com/Krisx306/extrusora-pet-esp32](https://github.com/Krisx306/extrusora-pet-esp32)
